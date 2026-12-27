# Hassan S. Amer — Digital Twin

[![Live Demo](https://img.shields.io/badge/Hugging%20Face-Live%20Space-yellow)](https://huggingface.co/spaces/hassan0701/hassan-digital-twin)
[![Backend API](https://img.shields.io/badge/Vercel-FastAPI%20Backend-black)](https://hassan-digital-twin.vercel.app/docs)

An AI Digital Twin conversational agent that represents **Hassan S. Amer** in the first person, answers questions grounded in `about_me.md` (in English or Arabic), logs unknown questions, and captures collaboration inquiries with real-time `ntfy.sh` notifications.

**Live Demo:** [https://huggingface.co/spaces/hassan0701/hassan-digital-twin](https://huggingface.co/spaces/hassan0701/hassan-digital-twin)  
**Backend API Docs:** [https://hassan-digital-twin.vercel.app/docs](https://hassan-digital-twin.vercel.app/docs)

---

## Architecture

Because Hugging Face **Gradio** and **Docker** Spaces require a paid **PRO** plan while **Static** Spaces are free, the app is split into two free-tier components so API keys remain strictly server-side:

```text
Visitor Browser
   │
   ▼
Hugging Face Static Space (index.html — no secrets)
   │  POST /chat
   ▼
Vercel Serverless FastAPI Backend (api.py)
   │
   ▼
Custom Agent Loop (agent.py) + about_me.md
   ├──► Groq LLM API (OpenAI-compatible SDK, via env vars)
   └──► Tool Dispatch (tools.py) ──► ntfy.sh notifications
```

- **Frontend:** Lightweight HTML/CSS/JS chat interface (`index.html`) hosted on Hugging Face Static Spaces.
- **Backend:** FastAPI (`api.py`) deployed on Vercel (`@vercel/python` via `vercel.json`) with CORS restricted to Hugging Face origins by default.
- **Agent Loop:** Manual `while`-loop orchestrator (`agent.py`) supporting multi-turn chat history, retry handling for transient API/rate-limit errors, and an explicit tool allowlist (`DISPATCH`).

---

## Features

- **Grounded Bio Q&A:** Answers strictly from `about_me.md` without inventing facts.
- **Bilingual Support:** Matches the visitor's language (English or Arabic) with automatic RTL/LTR text direction in the UI.
- **Tool Calling:**
  - `record_unknown_question`: Forwards questions not covered in `about_me.md` to Hassan via `ntfy.sh`.
  - `record_user_details`: Collects a visitor's name and email for collaboration requests and sends an `ntfy.sh` alert.
- **Local Gradio Interface:** Also includes `app.py` for running a standalone Gradio `ChatInterface` locally.

---

## Project Structure

```text
.
├── api.py                   # FastAPI wrapper (/health, /chat) deployed to Vercel
├── agent.py                 # Manual while-loop agent, system prompt, and retry logic
├── tools.py                 # Tool schemas and explicit dispatcher (ntfy.sh alerts)
├── config.py                # Provider/model settings and about_me.md loader
├── about_me.md              # Knowledge base / bio powering the digital twin
├── app.py                   # Gradio ChatInterface for local testing/reference
├── requirements.txt         # Lightweight backend dependencies (used by Vercel)
├── requirements-gradio.txt  # Dependencies for running app.py with Gradio locally
├── vercel.json              # Vercel serverless routing configuration for api.py
└── .gitignore               # Excludes .env and local caches from version control
```

> The static frontend (`index.html`) is hosted directly on the [Hugging Face Static Space](https://huggingface.co/spaces/hassan0701/hassan-digital-twin).

---

## Environment Variables

Secrets are stored in **Vercel Environment Variables** (or a local `.env` file) and are **not** committed to the repository or exposed to the frontend:

| Variable | Required | Description |
| :--- | :---: | :--- |
| `GROQ_API_KEY` | Yes* | API key for Groq (OpenAI-compatible endpoint). |
| `GROQ_MODEL` | Recommended | Model identifier (e.g., `openai/gpt-oss-120b`). |
| `NTFY_TOPIC` | Optional | Topic name on `ntfy.sh` for live notifications. |
| `ALLOWED_ORIGIN` | Optional | Comma-separated origin(s) to override the default Hugging Face CORS regex. |

*\*Alternative providers (`GEMINI_API_KEY` or `OPENAI_API_KEY`) can also be configured through `config.py`.*

---

## Running Locally

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/hassan0701/hassan-digital-twin.git](https://github.com/hassan0701/hassan-digital-twin.git)
   cd hassan-digital-twin
   ```

2. **Create a `.env` file** in the project root with your keys:
   ```env
   GROQ_API_KEY=your_groq_api_key
   GROQ_MODEL=openai/gpt-oss-120b
   NTFY_TOPIC=your_ntfy_topic
   ```

3. **Option A — Run the FastAPI backend:**
   ```bash
   pip install -r requirements.txt
   uvicorn api:app --reload
   ```
   - Health check: `http://127.0.0.1:8000/health`
   - Interactive docs: `http://127.0.0.1:8000/docs`

4. **Option B — Run the Gradio UI:**
   ```bash
   pip install -r requirements-gradio.txt
   python app.py
   ```
   - Local app: `http://127.0.0.1:7860`

---

## Deployment

- **Backend (Vercel):** Configured with `vercel.json` targeting `api.py` via `@vercel/python`. Dependencies are installed from `requirements.txt`, and secrets are managed via Vercel Environment Variables.
- **Frontend (Hugging Face Static Space):** Upload `index.html` pointing `API_URL` to the deployed Vercel URL (`https://hassan-digital-twin.vercel.app`).

---

## Security Notes

- No API keys or `ntfy` topics are committed in the repository files or static frontend.
- `.env` is ignored via `.gitignore`.
- Browser CORS requests to the backend are restricted to `*.hf.space` and `*.huggingface.co` origins by default (configurable via `ALLOWED_ORIGIN`).
