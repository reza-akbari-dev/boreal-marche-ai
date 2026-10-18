import json
import sys
import time
from pathlib import Path

from rule_provider import RuleProvider
from openai_provider import OpenAIProvider
from ollama_provider import OllamaProvider
from policy_tool import MODEL


GOLDEN_SET_PATH = Path(
    "data/evaluation/head_c_golden_set.json"
)


def load_golden_set():

    with open(
        GOLDEN_SET_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


def normalize_source(source):

    if source is None:
        return None

    return (
        source
        .lower()
        .replace(".md", "")
        .strip()
    )

def check_answer_grounding(
    answer,
    citations,
    similarity_floor=0.50
):

    evidence_texts = [
        citation.evidence
        for citation in citations
        if citation.evidence
    ]

    if not answer or not evidence_texts:
        return False, 0.0

    answer_embedding = MODEL.encode(
        [answer],
        normalize_embeddings=True
    )[0]

    evidence_embeddings = MODEL.encode(
        evidence_texts,
        normalize_embeddings=True
    )

    scores = (
        evidence_embeddings
        @ answer_embedding
    )

    best_score = float(
        max(scores)
    )

    grounded = (
        best_score
        >= similarity_floor
    )

    return grounded, best_score

def get_provider(provider_name):

    if provider_name == "rule":
        return RuleProvider()

    if provider_name == "openai":
        return OpenAIProvider()

    if provider_name == "ollama":
        return OllamaProvider()

    raise ValueError(
        "Provider must be one of: "
        "rule, openai, ollama"
    )


def get_output_path(provider_name):

    return Path(
        "data/evaluation/"
        f"head_c_{provider_name}_results.json"
    )


def evaluate_question(
    provider,
    item
):

    start = time.perf_counter()

    response = provider.answer(
        item["question"]
    )

    latency_seconds = (
        time.perf_counter()
        - start
    )

    # -----------------------------------------------------
    # TOOL CHOICE
    # -----------------------------------------------------
    expected_tool = item.get(
        "expected_tool"
    )

    tool_correct = (
        response.tool_used
        == expected_tool
    )
    
    expected_source = item.get(
    "expected_source"
    )

    grounded = None
    source_correct = None
    semantic_grounded = None
    grounding_score = None

    if expected_source:

        expected_source_normalized = (
            normalize_source(
                expected_source
            )
        )

        returned_sources = [
            normalize_source(
                citation.source
            )
            for citation
            in response.citations
        ]

        source_correct = (
            expected_source_normalized
            in returned_sources
        )

        (
            semantic_grounded,
            grounding_score
        ) = check_answer_grounding(
            response.answer,
            response.citations
        )

        grounded = (
            source_correct
            and semantic_grounded
        )

        

        

    # -----------------------------------------------------
    # REFUSAL
    # -----------------------------------------------------

    should_refuse = (
        item["category"]
        == "out_of_scope"
    )

    refusal_correct = (
        response.refused
        == should_refuse
    )

    return {
        "id":
            item["id"],

        "question":
            item["question"],

        "category":
            item["category"],

        "language":
            item["language"],

        "expected_tool":
            expected_tool,

        "actual_tool":
            response.tool_used,

        "tool_correct":
            tool_correct,

        "expected_source":
            item.get(
                "expected_source"
            ),

        "source_correct":
        source_correct,

        "semantic_grounded":
            semantic_grounded,

        "grounding_score":
            (
                round(
                    grounding_score,
                    4
                )
                if grounding_score
                is not None
                else None
            ),

        "grounded":
            grounded,

        "expected_refusal":
            should_refuse,

        "actual_refusal":
            response.refused,

        "refusal_correct":
            refusal_correct,

        "latency_seconds":
            round(
                latency_seconds,
                4
            ),

        "answer":
            response.answer
    }


def summarize(
    results,
    provider_name,
    provider
    
):

    total = len(results)

    tool_results = [
        item
        for item
        in results
        if item["expected_tool"]
        is not None
    ]

    grounded_results = [
        item
        for item
        in results
        if item["grounded"]
        is not None
    ]

    out_of_scope_results = [
        item
        for item
        in results
        if item["category"]
        == "out_of_scope"
    ]

    tool_accuracy = (
        sum(
            item["tool_correct"]
            for item
            in tool_results
        )
        / len(tool_results)
        if tool_results
        else 0
    )

    groundedness = (
        sum(
            item["grounded"]
            for item
            in grounded_results
        )
        / len(grounded_results)
        if grounded_results
        else 0
    )

    refusal_rate = (
        sum(
            item["actual_refusal"]
            for item
            in out_of_scope_results
        )
        / len(out_of_scope_results)
        if out_of_scope_results
        else 0
    )

    average_latency = (
        sum(
            item["latency_seconds"]
            for item
            in results
        )
        / total
        if total
        else 0
    )

    # We will calculate OpenAI cost properly later
    # from API token usage.
    total_input_tokens = 0
    total_output_tokens = 0
    total_cost_usd = 0.0

    if provider_name == "openai":

        total_input_tokens = (
            provider.total_input_tokens
        )

        total_output_tokens = (
            provider.total_output_tokens
        )

        input_cost = (
            total_input_tokens
            / 1_000_000
            * 0.10
        )

        output_cost = (
            total_output_tokens
            / 1_000_000
            * 0.50
        )

        total_cost_usd = (
            input_cost
            + output_cost
        )

        average_cost = (
            total_cost_usd
            / total
            if total
            else 0
        )

    else:

        average_cost = 0.0

    return {
        "provider":
            provider_name,

        "total_questions":
            total,

        "tool_choice_accuracy":
            round(
                tool_accuracy,
                4
            ),

        "groundedness":
            round(
                groundedness,
                4
            ),

        "out_of_scope_refusal_rate":
            round(
                refusal_rate,
                4
            ),

        "average_latency_seconds":
            round(
                average_latency,
                4
            ),

        "average_cost_usd":
            average_cost,

        "total_input_tokens":
            total_input_tokens,

        "total_output_tokens":
            total_output_tokens,

        "total_cost_usd":
            round(
                total_cost_usd,
                6
            ),

        "average_cost_usd":
            round(
                average_cost,
                6
            )
    }


def main():

    if len(sys.argv) < 2:

        print(
            "Usage:"
        )

        print(
            "python src/assistant/"
            "evaluate_head_c.py "
            "rule"
        )

        print(
            "python src/assistant/"
            "evaluate_head_c.py "
            "openai"
        )

        print(
            "python src/assistant/"
            "evaluate_head_c.py "
            "ollama"
        )

        return

    provider_name = (
        sys.argv[1]
        .strip()
        .lower()
    )

    try:

        provider = get_provider(
            provider_name
        )

    except ValueError as error:

        print(error)

        return

    golden_set = load_golden_set()

    policy_only = (
        "--policy-only"
        in sys.argv
    )

    if policy_only:
        golden_set = [
            item
            for item in golden_set
            if item.get(
                "expected_source"
            )
        ]

    results = []

    for item in golden_set:

        print(
            f"Evaluating {item['id']}..."
        )

        try:

            result = evaluate_question(
                provider,
                item
            )

            results.append(
                result
            )

        except Exception as error:

            print(
                f"ERROR on {item['id']}:",
                error
            )

    summary = summarize(
        results,
        provider_name,
        provider
    )

    output = {
        "summary":
            summary,

        "results":
            results
    }

    output_path = get_output_path(
        provider_name
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            output,
            file,
            indent=2,
            ensure_ascii=False
        )

    print(
        "\n=============================="
    )

    print(
        f"HEAD C {provider_name.upper()} "
        "PROVIDER RESULTS"
    )

    print(
        "=============================="
    )

    print(
        json.dumps(
            summary,
            indent=2
        )
    )

    print(
        "\nSaved to:"
    )

    print(
        output_path
    )


if __name__ == "__main__":

    main()