import json
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer


INDEX_DIR = Path(
    "data/gold/policy_index"
)

EMBEDDINGS_PATH = (
    INDEX_DIR
    / "policy_embeddings.npy"
)

CHUNKS_PATH = (
    INDEX_DIR
    / "policy_chunks.json"
)

CONFIG_PATH = (
    INDEX_DIR
    / "index_config.json"
)


def load_index():
    embeddings = np.load(
        EMBEDDINGS_PATH
    )

    with open(
        CHUNKS_PATH,
        "r",
        encoding="utf-8"
    ) as file:
        chunks = json.load(
            file
        )

    with open(
        CONFIG_PATH,
        "r",
        encoding="utf-8"
    ) as file:
        config = json.load(
            file
        )

    model = SentenceTransformer(
        config["embedding_model"]
    )

    return (
        model,
        embeddings,
        chunks
    )


def search_policy(
    query,
    model,
    embeddings,
    chunks,
    top_k=5
):
    query_embedding = model.encode(
        [query],
        normalize_embeddings=True
    )[0]

    scores = (
        embeddings
        @ query_embedding
    )

    best_indices = np.argsort(
        scores
    )[::-1][:top_k]

    results = []

    for index in best_indices:
        chunk = chunks[
            int(index)
        ]

        results.append(
            {
                "score":
                    float(
                        scores[index]
                    ),

                "document_id":
                    chunk[
                        "document_id"
                    ],

                "source":
                    chunk[
                        "source"
                    ],

                "section":
                    chunk[
                        "section"
                    ],

                "text":
                    chunk[
                        "text"
                    ]
            }
        )

    return results


if __name__ == "__main__":
    (
        model,
        embeddings,
        chunks
    ) = load_index()

    test_questions = [
        "What is the standard delivery time?",
        "Quel est le délai de livraison standard ?",
        "Puis-je retourner un produit non ouvert ?",
        "Mes points de fidélité expirent-ils ?"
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

        results = search_policy(
            query=question,
            model=model,
            embeddings=embeddings,
            chunks=chunks,
            top_k=3
        )

        for rank, result in enumerate(
            results,
            start=1
        ):
            print(
                f"\n--- RESULT {rank} ---"
            )

            print(
                "Score:",
                f"{result['score']:.4f}"
            )

            print(
                "Document:",
                result[
                    "document_id"
                ]
            )

            print(
                "Section:",
                result[
                    "section"
                ]
            )

            print(
                "Text:"
            )

            print(
                result["text"]
            )