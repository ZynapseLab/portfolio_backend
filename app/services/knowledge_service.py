import json
import math

from app.agent.llm import get_openrouter_client
from app.config import settings
from app.db.connection import get_connection

_knowledge_cache: list[dict] | None = None


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def load_knowledge_cache() -> None:
    """Load all knowledge entries into memory for in-process vector search."""
    global _knowledge_cache
    conn = get_connection()
    rows = conn.execute(
        "SELECT source_id, scope, sections, embedding FROM knowledge_base"
    ).fetchall()
    _knowledge_cache = [
        {
            "source_id": row["source_id"],
            "scope": row["scope"],
            "sections": json.loads(row["sections"]),
            "embedding": json.loads(row["embedding"]),
        }
        for row in rows
    ]


async def generate_embedding(text: str) -> list[float]:
    client = get_openrouter_client()
    response = await client.embeddings.create(
        model="openai/text-embedding-3-small",
        input=text,
    )
    return response.data[0].embedding


async def vector_search(
    query_embedding: list[float],
    scope: str,
    top_k: int | None = None,
    force_project: bool = False,
) -> list[dict]:
    if _knowledge_cache is None:
        load_knowledge_cache()

    profiles = ("jonathan", "pablo") if scope == "global" else (scope,)
    if top_k is None:
        top_k = (
            settings.RETRIEVAL_GLOBAL_K_PER_PROFILE
            if scope == "global" else settings.RETRIEVAL_PERSONAL_K
        )

    def select(group: str, limit: int) -> list[dict]:
        candidates = []
        for entry in _knowledge_cache:
            if entry["scope"] != group:
                continue
            # The team overview contains both developers' employment details.
            if scope != "global" and entry["source_id"].startswith("project/team_overview/"):
                continue
            score = _cosine_similarity(query_embedding, entry["embedding"])
            if settings.RETRIEVAL_MIN_SCORE > 0 and score < settings.RETRIEVAL_MIN_SCORE:
                continue
            candidates.append((score, entry))

        selected = []
        for score, entry in sorted(candidates, key=lambda pair: pair[0], reverse=True):
            if len(selected) >= limit:
                break
            if any(
                _cosine_similarity(entry["embedding"], previous["embedding"])
                >= settings.RETRIEVAL_DEDUPE_THRESHOLD
                for previous in selected
            ):
                continue
            selected.append({
                "source_id": entry["source_id"],
                "embedding": entry["embedding"],
                "sections": entry["sections"],
                "scope": group,
                "score": score,
                "selection": "project" if group == "project" else scope + "_profile",
            })
        return selected

    results = [doc for profile in profiles for doc in select(profile, top_k)]

    # Project documentation describes the chatbot itself. Adding it to every query
    # leaks its stack into the developers' answers, so include it only when the
    # classifier says the question is about the project, or when it is at least as
    # relevant as the best profile fragment.
    project = select("project", settings.RETRIEVAL_PROJECT_K)
    best_profile = max((doc["score"] for doc in results), default=float("-inf"))
    if project and (
        force_project
        or project[0]["score"] >= best_profile * settings.RETRIEVAL_PROJECT_MIN_RATIO
    ):
        results.extend(project)

    for doc in results:
        del doc["embedding"]
    return sorted(results, key=lambda doc: doc["score"], reverse=True)


def format_context(documents: list[dict]) -> str:
    if not documents:
        return "No relevant context found."

    parts = []
    for i, doc in enumerate(documents, 1):
        sections_text = "\n".join(doc.get("sections", []))
        scope = doc.get("scope", "unknown")
        label = "Proyecto" if scope == "project" else f"Perfil: {scope.title()}"
        parts.append(
            f"--- Document {i} (scope: {scope}) | {label} ---\n{sections_text}"
        )

    return "\n\n".join(parts)
