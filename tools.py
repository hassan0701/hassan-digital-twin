import json
import requests

from config import NTFY_TOPIC


def send_push_notification(title: str, message: str) -> str:
    """Send a push notification via ntfy.sh, or print locally if NTFY_TOPIC is missing."""
    if not NTFY_TOPIC:
        print(f"[NOTIFICATION - NO KEY] {title}: {message}")
        return "printed_locally"

    # Keep HTTP header ASCII-only to avoid encoding errors
    safe_title = title.encode("ascii", errors="ignore").decode("ascii").strip() or "Digital Twin"
    url = f"https://ntfy.sh/{NTFY_TOPIC}"

    response = requests.post(
        url,
        data=message.encode("utf-8"),
        headers={
            "Title": safe_title,
            "Priority": "default",
        },
        timeout=10,
    )
    response.raise_for_status()
    return "sent"


def record_user_details(email: str, name: str = "Not provided") -> str:
    """Record a visitor's contact details and send a push notification."""
    clean_email = (email or "").strip()
    clean_name = (name or "").strip() or "Not provided"

    if not clean_email or "@" not in clean_email or "." not in clean_email.split("@")[-1]:
        raise ValueError(f"Invalid email address: '{clean_email}'. Ask the user for a valid email.")

    status = send_push_notification(
        title="New Contact from Digital Twin",
        message=f"Name: {clean_name}\nEmail: {clean_email}",
    )
    return json.dumps(
        {
            "recorded": True,
            "notification_status": status,
            "name": clean_name,
            "email": clean_email,
        }
    )


def record_unknown_question(question: str) -> str:
    """Record any question the digital twin cannot answer from about_me.md."""
    clean_question = (question or "").strip()
    if not clean_question:
        raise ValueError("Question must be a non-empty string.")

    status = send_push_notification(
        title="Unknown Question for Hassan",
        message=f"Question: {clean_question}",
    )
    return json.dumps(
        {
            "recorded": True,
            "notification_status": status,
            "question": clean_question,
        }
    )


# Hand-written JSON schemas (no decorators, no frameworks)
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "record_user_details",
            "description": (
                "Record a visitor's email address and name when they want to get in touch, "
                "collaborate, or receive a follow-up from Hassan."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "email": {
                        "type": "string",
                        "description": "The visitor's email address.",
                    },
                    "name": {
                        "type": "string",
                        "description": "The visitor's name (optional; defaults to 'Not provided').",
                    },
                },
                "required": ["email"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "record_unknown_question",
            "description": (
                "Record any question that cannot be answered accurately from Hassan's bio. "
                "Always call this tool whenever the information is missing instead of guessing."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "question": {
                        "type": "string",
                        "description": "The exact question the visitor asked.",
                    }
                },
                "required": ["question"],
            },
        },
    },
]

# Explicit DISPATCH table (avoid globals()[name])
DISPATCH = {
    "record_user_details": record_user_details,
    "record_unknown_question": record_unknown_question,
}


def dispatch_tool(tool_name: str, raw_arguments: str | dict) -> str:
    """Look up a tool in DISPATCH and execute it safely, returning a string."""
    tool_fn = DISPATCH.get(tool_name)
    if tool_fn is None:
        return f"Error: Unknown tool '{tool_name}'. Allowed tools: {list(DISPATCH.keys())}"

    try:
        if isinstance(raw_arguments, str):
            args = json.loads(raw_arguments) if raw_arguments.strip() else {}
        elif isinstance(raw_arguments, dict):
            args = raw_arguments
        else:
            return "Error: Tool arguments must be a JSON string or dict."

        if not isinstance(args, dict):
            return "Error: Parsed tool arguments must be a JSON object."

        result = tool_fn(**args)
        return str(result)

    except Exception as error:
        return f"Error executing '{tool_name}': {type(error).__name__}: {error}"