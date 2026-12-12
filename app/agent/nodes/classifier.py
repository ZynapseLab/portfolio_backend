import json
import logging
import re

from app.agent.llm import classify_message
from app.agent.state import AgentState
from app.services.prompt_service import get_prompt

logger = logging.getLogger(__name__)
REQUIRED_CONTACT_FIELDS = {"name", "email", "subject", "message"}


async def classify(state: AgentState) -> dict:
    classifier_prompt = get_prompt("classifier_prompt")
    user_message = state["user_message"]

    conversation_history = state.get("conversation_history", [])
    raw = await classify_message(user_message, classifier_prompt, conversation_history)

    parse_ok = True
    classification_raw = ""

    valid = {"IN_DOMAIN", "OUT_OF_DOMAIN", "PROMPT_INJECTION", "CONTACT"}
    valid_scopes = {"jonathan", "pablo", "global"}
    try:
        block = re.fullmatch(r"```(?:json)?\s*(.*?)```", raw.strip(), re.IGNORECASE | re.DOTALL)
        parsed = json.loads(block.group(1) if block else raw)
        classification = parsed["classification"]
        if classification not in valid:
            raise ValueError
        language = parsed.get("language", "en")
        if not isinstance(language, str) or not re.fullmatch(
            r"[^\W\d_]{2,20}(?:[-_][a-zA-Z]{2,4})?", language
        ):
            language = "en"
        contact_data = parsed.get("contact_data") or {}
        if classification == "CONTACT" and not isinstance(contact_data, dict):
            raise ValueError
        resolved_scope = parsed.get("resolved_scope", "")
        if resolved_scope not in valid_scopes:
            resolved_scope = ""
        about_project = parsed.get("about_project") is True
        classification_raw = classification
    except (ValueError, KeyError, TypeError):
        logger.warning("Invalid classifier response; falling back to OUT_OF_DOMAIN")
        parse_ok = False
        classification = "OUT_OF_DOMAIN"
        language = "en"
        contact_data = {}
        resolved_scope = ""
        about_project = False

    # Override scope when the classifier narrows it from global.
    scope_in = state.get("scope", "global")
    current_scope = scope_in
    if current_scope == "global" and resolved_scope in valid_scopes and resolved_scope != "global":
        current_scope = resolved_scope

    result: dict = {
        "classification": classification,
        "detected_language": language,
        "scope": current_scope,
        "scope_in": scope_in,
        "resolved_scope_raw": str(resolved_scope),
        "classification_raw": classification_raw,
        "classifier_parse_ok": parse_ok,
        "about_project": about_project,
    }

    if classification == "CONTACT":
        provided = {k for k, v in contact_data.items() if v}
        missing = REQUIRED_CONTACT_FIELDS - provided

        if missing:
            result["classification"] = "CONTACT_INCOMPLETE"
            result["contact_data"] = contact_data
            result["missing_contact_fields"] = sorted(missing)
        else:
            result["contact_data"] = contact_data

    return result
