from app.agent.state import AgentState
from app.config import settings
from app.services.knowledge_service import (
    format_context,
    generate_embedding,
    vector_search,
)


async def retrieve(state: AgentState) -> dict:
    user_message = state["user_message"]
    scope = state["scope"]

    query = user_message
    if 0 < len(user_message.split()) <= settings.RETRIEVAL_HISTORY_MAX_WORDS:
        for message in reversed(state.get("conversation_history", [])):
            if message["role"] == "user":
                query = f"{message['content']}\n{user_message}"
                break

    embedding = await generate_embedding(query)
    documents = await vector_search(
        embedding, scope, force_project=state.get("about_project", False)
    )
    context = format_context(documents)

    # Metadata only (no user text): which fragments were retrieved and how they scored.
    trace = [
        {
            "rank": i,
            "selection": d.get("selection"),
            "with_history": query != user_message,
            "source_id": d.get("source_id"),
            "scope": d.get("scope"),
            "score": round(d.get("score", 0.0), 4),
        }
        for i, d in enumerate(documents, 1)
    ]

    return {"retrieved_context": context, "retrieval_trace": trace}
