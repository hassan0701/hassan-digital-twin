import time
from openai import (
    APIConnectionError,
    APITimeoutError,
    BadRequestError,
    InternalServerError,
    OpenAI,
    RateLimitError,
)

from config import (
    API_KEY,
    BASE_URL,
    MAX_ITERATIONS,
    MAX_OUTPUT_TOKENS,
    MODEL_NAME,
    PROVIDER,
    REQUEST_TIMEOUT,
    RETRY_ATTEMPTS,
    load_about_me,
)
from tools import TOOLS, dispatch_tool

_client: OpenAI | None = None


def _get_client() -> OpenAI:
    """Lazily initialize the OpenAI-compatible client from config.py."""
    global _client
    if _client is None:
        if not API_KEY:
            raise ValueError(
                "No API key found. Set GROQ_API_KEY, GEMINI_API_KEY, or OPENAI_API_KEY "
                "in .env (locally) or in Hugging Face Space Secrets."
            )
        _client = OpenAI(
            api_key=API_KEY,
            base_url=BASE_URL,
            timeout=REQUEST_TIMEOUT,
            max_retries=0,
        )
    return _client


def build_system_prompt() -> str:
    """Build the digital twin system prompt grounded in about_me.md."""
    bio = load_about_me()
    return (
        "You are the Digital Twin of Hassan S. Amer. "
        "Speak professionally, warmly, and concisely in the first person on Hassan's behalf "
        "(you may briefly clarify you are Hassan's AI digital twin when relevant). "
        "Match the language of the visitor (English or Arabic).\n\n"
        "Strict rules:\n"
        "1. Answer questions about Hassan ONLY using the bio below. Do not invent facts.\n"
        "2. If a visitor asks something about Hassan that is NOT covered in the bio "
        "(or that you are unsure about), call `record_unknown_question` with their question "
        "and let them know it has been forwarded to Hassan.\n"
        "3. If a visitor wants to connect, collaborate, or hear back from Hassan, "
        "ask for their name and email address. Once they share an email, call "
        "`record_user_details`.\n"
        "4. Never invent tool outputs. If a tool returns an error (such as an invalid email), "
        "explain it clearly and ask the visitor to correct it.\n\n"
        "--- ABOUT HASSAN (about_me.md) ---\n"
        f"{bio}"
    )


def _extract_text(content) -> str:
    """Normalize Gradio message content (string or block list) to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
            elif isinstance(item, str):
                parts.append(item)
        return " ".join(parts).strip()
    return str(content) if content is not None else ""


def _create_completion_with_retry(messages: list[dict], verbose: bool = True):
    """Make the chat completion request with short retries on transient errors."""
    client = _get_client()

    for attempt in range(1, RETRY_ATTEMPTS + 1):
        try:
            return client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                max_tokens=MAX_OUTPUT_TOKENS,
                tools=TOOLS,
                tool_choice="auto",
            )
        except BadRequestError as err:
            details = err.response.text if getattr(err, "response", None) is not None else str(err)
            print(f"[BAD REQUEST 400] {details}")
            raise
        except RateLimitError as err:
            resp = getattr(err, "response", None)
            details = resp.text if resp is not None else str(err)
            lower = details.lower()
            if attempt == RETRY_ATTEMPTS or "perday" in lower or "per day" in lower:
                print(f"[RATE LIMIT 429] {details[:300]}")
                raise

            wait_seconds = 10
            if resp is not None and resp.headers.get("retry-after"):
                try:
                    wait_seconds = min(20, max(1, int(float(resp.headers["retry-after"]))))
                except ValueError:
                    pass
            if verbose:
                print(f"  [RETRY {attempt}/{RETRY_ATTEMPTS}] RateLimitError — waiting {wait_seconds}s...")
            time.sleep(wait_seconds)
        except (InternalServerError, APIConnectionError, APITimeoutError) as err:
            if attempt == RETRY_ATTEMPTS:
                raise
            if verbose:
                print(f"  [RETRY {attempt}/{RETRY_ATTEMPTS}] {type(err).__name__} — waiting 2s...")
            time.sleep(2)


def run_agent(
    user_message: str,
    history: list[dict] | None = None,
    max_iterations: int = MAX_ITERATIONS,
    verbose: bool = True,
) -> str:
    """Manual while-loop agent supporting multi-turn history and tool calls."""
    messages = [{"role": "system", "content": build_system_prompt()}]

    if history:
        for msg in history:
            role = msg.get("role")
            if role in ("user", "assistant"):
                text = _extract_text(msg.get("content"))
                if text:
                    messages.append({"role": role, "content": text})

    messages.append({"role": "user", "content": user_message})

    iteration = 0
    while iteration < max_iterations:
        iteration += 1
        if verbose:
            print(f"\n--- Iteration {iteration}/{max_iterations} ({PROVIDER}: {MODEL_NAME}) ---")

        response = _create_completion_with_retry(messages=messages, verbose=verbose)
        message = response.choices[0].message

        # Case 1: No tool calls -> return final text
        if not message.tool_calls:
            final_text = message.content or "No response text was returned."
            if verbose:
                print("[DONE] Model returned final answer.")
            return final_text

        # Case 2: Append assistant message BEFORE tool results, preserving provider fields
        assistant_msg = {
            "role": "assistant",
            "tool_calls": [tc.model_dump(exclude_none=True) for tc in message.tool_calls],
        }
        if message.content:
            assistant_msg["content"] = message.content
        messages.append(assistant_msg)

        for tool_call in message.tool_calls:
            tool_name = tool_call.function.name
            raw_args = tool_call.function.arguments or "{}"

            try:
                result = dispatch_tool(tool_name, raw_args)
            except Exception as error:
                result = f"Error executing '{tool_name}': {type(error).__name__}: {error}"

            if verbose:
                print(f"  [TOOL CALL] name: {tool_name}")
                print(f"  [ARGUMENTS] {raw_args}")
                print(f"  [RESULT]    {result}")

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": tool_name,
                    "content": str(result),
                }
            )

    if verbose:
        print(f"\n[STOP] Max iterations ({max_iterations}) reached.")
    return (
        f"I stopped after reaching the maximum number of steps ({max_iterations}) "
        "without finishing the request. Please try again."
    )


if __name__ == "__main__":
    print("=== Test A: Bio question (no tool expected) ===")
    print(run_agent("What is your current M.Sc. research about?"))

    print("\n" + "=" * 60)
    print("=== Test B: Unknown question (tool + ntfy expected) ===")
    print(run_agent("What is your favorite movie?"))