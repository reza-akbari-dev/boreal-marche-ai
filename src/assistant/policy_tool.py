from typing import List, Literal

from pydantic import BaseModel, Field

from policy_search import (
    load_index,
    search_policy
)


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

SIMILARITY_FLOOR = 0.50
TOP_K = 3


# ---------------------------------------------------------
# PYDANTIC MODELS
# ---------------------------------------------------------

class PolicyCitation(BaseModel):
    document_id: str
    source: str
    section: str
    score: float
    text: str


class PolicySearchResponse(BaseModel):
    status: Literal[
        "found",
        "no_match"
    ]

    query: str

    best_score: float = Field(
        ge=0.0,
        le=1.0
    )

    answer_allowed: bool

    message: str

    citations: List[
        PolicyCitation
    ]


# ---------------------------------------------------------
# LOAD INDEX ONCE
# ---------------------------------------------------------

MODEL, EMBEDDINGS, CHUNKS = (
    load_index()
)


# ---------------------------------------------------------
# TOOL
# ---------------------------------------------------------

def policy_search_tool(
    query: str
) -> PolicySearchResponse:

    results = search_policy(
        query=query,
        model=MODEL,
        embeddings=EMBEDDINGS,
        chunks=CHUNKS,
        top_k=TOP_K
    )

    if not results:
        return PolicySearchResponse(
            status="no_match",
            query=query,
            best_score=0.0,
            answer_allowed=False,
            message=(
                "I could not find relevant "
                "policy information. Please "
                "contact Customer Service."
            ),
            citations=[]
        )

    best_score = (
        results[0]["score"]
    )

    # -----------------------------------------------------
    # SIMILARITY GUARDRAIL
    # -----------------------------------------------------

    if best_score < SIMILARITY_FLOOR:
        return PolicySearchResponse(
            status="no_match",
            query=query,
            best_score=best_score,
            answer_allowed=False,
            message=(
                "I could not find policy "
                "information with enough "
                "confidence to answer. "
                "Please contact a human "
                "Customer Service "
                "representative."
            ),
            citations=[]
        )

    citations = [
        PolicyCitation(
            document_id=result[
                "document_id"
            ],
            source=result[
                "source"
            ],
            section=result[
                "section"
            ],
            score=result[
                "score"
            ],
            text=result[
                "text"
            ]
        )
        for result in results
    ]

    return PolicySearchResponse(
        status="found",
        query=query,
        best_score=best_score,
        answer_allowed=True,
        message=(
            "Relevant policy information "
            "was found."
        ),
        citations=citations
    )


# ---------------------------------------------------------
# TEST
# ---------------------------------------------------------

if __name__ == "__main__":

    test_questions = [
        "What is the standard delivery time?",

        "Quel est le délai de livraison standard ?",

        "Mes points de fidélité expirent-ils ?",

        "Who will win the next World Cup?"
    ]

    for question in test_questions:

        print(
            "\n=================================="
        )

        print(
            "QUESTION:"
        )

        print(
            question
        )

        response = (
            policy_search_tool(
                question
            )
        )

        print(
            response.model_dump_json(
                indent=2
            )
        )