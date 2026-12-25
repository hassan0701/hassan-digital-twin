import gradio as gr

from agent import run_agent


def _normalize_history(history) -> list[dict]:
    """Convert Gradio chat history into OpenAI-style {role, content} dicts."""
    normalized: list[dict] = []
    if not history:
        return normalized

    for item in history:
        # Format 1: OpenAI-style message dicts (Gradio 5/6)
        if isinstance(item, dict):
            role = item.get("role")
            if role in ("user", "assistant"):
                normalized.append({"role": role, "content": item.get("content", "")})
        # Format 2: Legacy (user, assistant) tuple/list pairs
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            user_msg, bot_msg = item
            if user_msg:
                normalized.append({"role": "user", "content": user_msg})
            if bot_msg:
                normalized.append({"role": "assistant", "content": bot_msg})

    return normalized


def chat(message, history) -> str:
    """Gradio ChatInterface callback wrapping the manual agent loop."""
    if isinstance(message, dict):
        text = str(message.get("text", "")).strip()
    else:
        text = str(message).strip()

    if not text:
        return "Please enter a message so I can help you."

    clean_history = _normalize_history(history)

    try:
        return run_agent(
            user_message=text,
            history=clean_history,
            verbose=True,
        )
    except Exception as error:
        print(f"[APP ERROR] {type(error).__name__}: {error}")
        return (
            "Sorry, I couldn't complete that request right now "
            "(likely a temporary API or rate-limit issue). Please try again in a moment."
        )


demo = gr.ChatInterface(
    fn=chat,
    title="Hassan S. Amer — Digital Twin",
    description=(
        "Ask me about my M.Sc. research, teaching, AI/CV projects, and technical stack. "
        "Want to collaborate? Share your name and email and I'll notify Hassan."
    ),
    examples=[
        "What is your current M.Sc. research about?",
        "What AI and RAG projects have you built?",
        "I'd like to collaborate on a computer vision project. How can I reach you?",
        "What is your favorite movie?",
    ],
)

if __name__ == "__main__":
    demo.launch()