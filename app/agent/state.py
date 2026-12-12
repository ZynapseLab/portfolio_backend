from typing import TypedDict


class AgentState(TypedDict, total=False):
    # Input
    user_message: str
    scope: str
    conversation_history: list[dict]
    ip: str

    # Classification
    classification: str
    detected_language: str

    # Observability (metadata only; never user text)
    scope_in: str
    resolved_scope_raw: str
    classification_raw: str
    classifier_parse_ok: bool
    about_project: bool
    retrieval_trace: list[dict]

    # RAG
    retrieved_context: str

    # Generation
    full_response: str
    _messages: list[dict]

    # Contact
    contact_data: dict
    contact_result: str
    missing_contact_fields: list[str]
