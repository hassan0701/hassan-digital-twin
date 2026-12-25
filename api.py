import os
from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from agent import run_agent

app = FastAPI(title="Hassan Digital Twin API")

# Allow Hugging Face Spaces origins by default, or lock to specific origin(s) via ALLOWED_ORIGIN
allowed_origin = os.getenv("ALLOWED_ORIGIN", "").strip()
cors_kwargs = {
    "allow_credentials": False,
    "allow_methods": ["GET", "POST", "OPTIONS"],
    "allow_headers": ["Content-Type"],
}
if allowed_origin:
    cors_kwargs["allow_origins"] = [
        origin.strip().rstrip("/")
        for origin in allowed_origin.split(",")
        if origin.strip()
    ]
else:
    cors_kwargs["allow_origin_regex"] = r"^https://.*\.(hf\.space|huggingface\.co)$"

app.add_middleware(CORSMiddleware, **cors_kwargs)


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[HistoryMessage] = Field(default_factory=list)


class ChatResponse(BaseModel):
    reply: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest):
    text = payload.message.strip()
    if not text:
        return ChatResponse(reply="Please enter a message so I can help you.")

    clean_history = [
        {"role": msg.role, "content": msg.content}
        for msg in payload.history[-16:]
        if msg.content.strip()
    ]

    try:
        reply = run_agent(
            user_message=text,
            history=clean_history,
            verbose=True,
        )
        return ChatResponse(reply=reply)
    except Exception as error:
        print(f"[API ERROR] {type(error).__name__}: {error}")
        return ChatResponse(
            reply=(
                "Sorry, I couldn't complete that request right now "
                "(likely a temporary API or rate-limit issue). Please try again in a moment."
            )
        )