import json
import re
from pathlib import Path

import numpy as np

from sentence_transformers import SentenceTransformer


POLICY_DIR = Path(
    "data/policies"
)

OUTPUT_DIR = Path(
    "data/gold/policy_index"
)

MODEL_NAME = (
    "sentence-transformers/"
    "paraphrase-multilingual-MiniLM-L12-v2"
)

CHUNK_SIZE = 800
CHUNK_OVERLAP = 150


def read_policy_files():
    documents = []

    for path in sorted(
        POLICY_DIR.glob("*.md")
    ):
        text = path.read_text(
            encoding="utf-8"
        )

        documents.append(
            {
                "source": path.name,
                "document_id": path.stem,
                "text": text
            }
        )

    return documents


def extract_title(text):
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()

    return "Untitled"


def split_into_sections(text):
    sections = []

    current_heading = "Introduction"
    current_lines = []

    for line in text.splitlines():
        if line.startswith("## "):
            if current_lines:
                sections.append(
                    {
                        "heading":
                            current_heading,
                        "text":
                            "\n".join(
                                current_lines
                            ).strip()
                    }
                )

            current_heading = (
                line[3:].strip()
            )

            current_lines = []

        else:
            current_lines.append(
                line
            )

    if current_lines:
        sections.append(
            {
                "heading":
                    current_heading,
                "text":
                    "\n".join(
                        current_lines
                    ).strip()
            }
        )

    return sections


def split_long_text(
    text,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):
    text = re.sub(
        r"\s+",
        " ",
        text
    ).strip()

    if len(text) <= chunk_size:
        return [text]

    chunks = []

    start = 0

    while start < len(text):
        end = min(
            start + chunk_size,
            len(text)
        )

        chunk = text[
            start:end
        ]

        # Try to end at a sentence.
        if end < len(text):
            sentence_end = max(
                chunk.rfind(". "),
                chunk.rfind("? "),
                chunk.rfind("! ")
            )

            if sentence_end > 300:
                end = (
                    start
                    + sentence_end
                    + 1
                )

                chunk = text[
                    start:end
                ]

        chunks.append(
            chunk.strip()
        )

        if end >= len(text):
            break

        start = max(
            end - overlap,
            start + 1
        )

    return chunks


def build_chunks(documents):
    chunks = []

    chunk_number = 0

    for document in documents:
        title = extract_title(
            document["text"]
        )

        sections = split_into_sections(
            document["text"]
        )

        for section in sections:
            section_chunks = (
                split_long_text(
                    section["text"]
                )
            )

            for local_index, text in enumerate(
                section_chunks
            ):
                if not text:
                    continue

                chunks.append(
                    {
                        "chunk_id":
                            f"chunk_{chunk_number:04d}",

                        "document_id":
                            document[
                                "document_id"
                            ],

                        "source":
                            document[
                                "source"
                            ],

                        "title":
                            title,

                        "section":
                            section[
                                "heading"
                            ],

                        "section_chunk":
                            local_index,

                        "text":
                            text,

                        "character_count":
                            len(text)
                    }
                )

                chunk_number += 1

    return chunks


if __name__ == "__main__":
    print(
        "Loading policy documents..."
    )

    documents = read_policy_files()

    print(
        "Documents:",
        len(documents)
    )

    chunks = build_chunks(
        documents
    )

    print(
        "Chunks:",
        len(chunks)
    )

    print(
        "\nLoading multilingual "
        "embedding model..."
    )

    model = SentenceTransformer(
        MODEL_NAME
    )

    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    print(
        "Creating embeddings..."
    )

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    embeddings = np.asarray(
        embeddings,
        dtype=np.float32
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    embeddings_path = (
        OUTPUT_DIR
        / "policy_embeddings.npy"
    )

    metadata_path = (
        OUTPUT_DIR
        / "policy_chunks.json"
    )

    config_path = (
        OUTPUT_DIR
        / "index_config.json"
    )

    np.save(
        embeddings_path,
        embeddings
    )

    with open(
        metadata_path,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            chunks,
            file,
            indent=2,
            ensure_ascii=False
        )

    config = {
        "embedding_model":
            MODEL_NAME,

        "embedding_dimension":
            int(
                embeddings.shape[1]
            ),

        "document_count":
            len(documents),

        "chunk_count":
            len(chunks),

        "chunk_size":
            CHUNK_SIZE,

        "chunk_overlap":
            CHUNK_OVERLAP,

        "normalized_embeddings":
            True
    }

    with open(
        config_path,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            config,
            file,
            indent=2,
            ensure_ascii=False
        )

    print(
        "\n=============================="
    )

    print(
        "POLICY INDEX BUILT"
    )

    print(
        "=============================="
    )

    print(
        "Documents:",
        len(documents)
    )

    print(
        "Chunks:",
        len(chunks)
    )

    print(
        "Embedding shape:",
        embeddings.shape
    )

    print(
        "\nSaved:"
    )

    print(
        embeddings_path
    )

    print(
        metadata_path
    )

    print(
        config_path
    )