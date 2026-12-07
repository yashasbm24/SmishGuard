
import re
import torch

from functools import lru_cache
from sentence_transformers import SentenceTransformer, util


@lru_cache(maxsize=1)
def load_semantic_model():

    device = "cuda" if torch.cuda.is_available() else "cpu"

    return SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2",
        device=device
    )


def create_chunks(text, size, overlap):

    model = load_semantic_model()

    tokens = model.tokenizer.encode(
        text,
        add_special_tokens=False,
        truncation=False,
        verbose=False
    )

    chunks = []

    for start in range(0, len(tokens), size - overlap):

        chunks.append(
            model.tokenizer.decode(
                tokens[start:start + size],
                skip_special_tokens=True
            )
        )

        if start + size >= len(tokens):
            break

    return chunks


def compare_semantics(message, content):

    # Include all available landing-page content
    website_text = "\n".join([
        str(content.get("title") or ""),
        str(content.get("description") or ""),
        str(content.get("full_text") or ""),
        " ".join(content.get("headings") or []),
        " ".join(content.get("paragraphs") or []),
        " ".join(content.get("buttons") or [])
    ])

    message = re.sub(
        r"https?://\S+", "", message
    ).strip()

    if not message or not website_text.strip():

        return {
            "status": "unavailable",
            "strong_agreement": False,
            "matches": []
        }

    message_sections = create_chunks(
        message, 40, 8
    )

    website_chunks = []

    for size, overlap in [
        (16, 8),
        (48, 24),
        (100, 30)
    ]:

        website_chunks.extend(
            create_chunks(
                website_text, size, overlap
            )
        )

    website_chunks = list(
        dict.fromkeys(website_chunks)
    )

    model = load_semantic_model()

    message_vectors = model.encode(
        message_sections,
        convert_to_tensor=True,
        normalize_embeddings=True
    )

    website_vectors = model.encode(
        website_chunks,
        convert_to_tensor=True,
        normalize_embeddings=True,
        batch_size=32
    )

    matrix = util.cos_sim(
        message_vectors,
        website_vectors
    )

    matches = []

    for i, section in enumerate(message_sections):

        index = int(matrix[i].argmax().item())

        matches.append({
            "message_section": section,
            "website_match": website_chunks[index],
            "similarity": round(
                float(matrix[i][index].item()), 4
            )
        })

    scores = [
        item["similarity"] for item in matches
    ]

    strong_matches = sum(
        score >= 0.75 for score in scores
    )

    return {
        "status": "completed",
        "model": "all-MiniLM-L6-v2",
        "website_characters": len(website_text),
        "website_chunks": len(website_chunks),
        "mean_similarity": sum(scores) / len(scores),
        "maximum_similarity": max(scores),
        "strong_matches": strong_matches,
        "strong_agreement": strong_matches >= 2,
        "matches": matches
    }
