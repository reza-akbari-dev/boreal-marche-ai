import json
import sys
from pathlib import Path


ASSISTANT_PATH = Path(
    "src/assistant"
).resolve()

sys.path.insert(
    0,
    str(ASSISTANT_PATH)
)

from rule_provider import RuleProvider


GOLDEN_SET_PATH = Path(
    "data/evaluation/head_c_golden_set.json"
)


def test_head_c_tool_choice_accuracy():

    with open(
        GOLDEN_SET_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        golden_set = json.load(file)

    tool_questions = [
        item
        for item in golden_set
        if item.get("expected_tool")
        is not None
    ]

    provider = RuleProvider()

    correct = 0

    for item in tool_questions:

        actual_tool = provider.choose_tool(
            item["question"]
        )

        if (
            actual_tool
            == item["expected_tool"]
        ):
            correct += 1

    accuracy = (
        correct
        / len(tool_questions)
    )

    print(
        f"Tool-choice accuracy: "
        f"{accuracy:.2%}"
    )

    assert accuracy >= 0.90, (
        f"Tool-choice accuracy dropped to "
        f"{accuracy:.2%}"
    )