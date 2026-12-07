
import re
from sentence_transformers import util
from semantic_comparison import load_semantic_model


def create_chunks(text, size=48, overlap=16):

    model = load_semantic_model()

    tokens = model.tokenizer.encode(
        text,
        add_special_tokens=False,
        truncation=False,
        verbose=False
    )

    chunks = []

    for start in range(0, len(tokens), size - overlap):

        chunk = tokens[start:start + size]

        chunks.append(
            model.tokenizer.decode(
                chunk,
                skip_special_tokens=True
            )
        )

        if start + size >= len(tokens):
            break

    return chunks


def compare_semantics(message, content):

    # ======================================
    # 1. COMPLETE WEBSITE INFORMATION
    # ======================================

    website_text = "\n".join([
        str(content.get("title") or ""),
        str(content.get("description") or ""),
        str(content.get("full_text") or ""),
        " ".join(content.get("headings") or []),
        " ".join(content.get("paragraphs") or []),
        " ".join(content.get("buttons") or [])
    ])

    # Remove URLs from the message
    message = re.sub(
        r"https?://\S+", "", message
    ).strip()

    if not message or not website_text.strip():

        return {
            "status": "unavailable",
            "semantic_points": None,
            "matches": []
        }

    # ======================================
    # 2. MESSAGE SEGMENTATION
    # ======================================

    protected = re.sub(
        r"(?<=\d)\.(?=\d)",
        "<DOT>",
        message
    )

    protected = re.sub(
        r"\b(sun|mon|tue|wed|thu|fri|sat)\.",
        r"\1<DOT>",
        protected,
        flags=re.IGNORECASE
    )

    sections = [
        text.replace("<DOT>", ".").strip()
        for text in re.split(
            r"\n+|(?<=[.!?])\s+",
            protected
        )
        if text.strip()
    ]

    message_chunks = [
        chunk
        for section in sections
        for chunk in create_chunks(section, 40, 0)
    ]

    message_chunks = list(
        dict.fromkeys(message_chunks)
    )

    # ======================================
    # 3. MULTI-SCALE WEBSITE CHUNKING
    # ======================================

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

    if not message_chunks or not website_chunks:

        return {
            "status": "unavailable",
            "semantic_points": None,
            "matches": []
        }

    # ======================================
    # 4. TRANSFORMER COMPARISON
    # ======================================

    model = load_semantic_model()

    message_vectors = model.encode(
        message_chunks,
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

    for i, section in enumerate(message_chunks):

        index = int(matrix[i].argmax().item())

        score = float(matrix[i][index].item())

        if score >= 0.75:
            agreement = "strong"
            support = 1.0

        elif score >= 0.55:
            agreement = "partial"
            support = 0.5

        elif score >= 0.40:
            agreement = "weak"
            support = 0.25

        else:
            agreement = "none"
            support = 0.0

        matches.append({
            "message_section": section,
            "website_match": website_chunks[index],
            "similarity": round(score, 4),
            "agreement": agreement,
            "support": support
        })

    # ======================================
    # 5. GRADED SEMANTIC SCORING
    # ======================================

    coverage = sum(
        item["support"] for item in matches
    ) / len(matches)

    if coverage >= 0.75:
        points = 3
        level = "strong"

    elif coverage >= 0.40:
        points = 2
        level = "partial"

    elif coverage >= 0.15:
        points = 1
        level = "weak"

    else:
        points = 0
        level = "none"

    scores = [
        item["similarity"] for item in matches
    ]

    return {
        "status": "completed",
        "model": "all-MiniLM-L6-v2",
        "website_characters": len(website_text),
        "website_chunks": len(website_chunks),
        "message_chunks": len(message_chunks),
        "mean_similarity": sum(scores) / len(scores),
        "maximum_similarity": max(scores),
        "coverage": round(coverage, 4),
        "semantic_points": points,
        "agreement_level": level,
        "strong_matches": sum(
            score >= 0.75 for score in scores
        ),
        "strong_agreement": points == 3,
        "matches": matches
    }
