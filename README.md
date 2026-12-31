# Coffee Buddy

A warm, supportive AI companion built with **Vue 3**, **FastAPI**, and **Gemini (`gemini-3.5-flash-lite`)**. Coffee Buddy helps with everyday projects, talking through problems, fixing papers, managing time, and suggesting drinks tailored to your mood.

## Features

- **Project Buddy** — brainstorm ideas, break down projects into steps, and debug code.
- **Talk It Out** — vent, reflect, or work through a problem with a calm, supportive listener.
- **Fix My Paper** — proofread drafts, fix grammar, improve clarity and flow, and review key edits.
- **Manage My Time** — prioritize tasks, plan around deadlines, and build realistic schedules with breaks.
- **Coffee & Drinks** — get drink recommendations matched to your mood, activity, and health notes (e.g., low-acid or low-caffeine options).
- **Polished Chat Experience**
  - Smooth coffee-cup **Thinking** shimmer indicator with rising steam and pulsing dots.
  - Fluid typing reveal animation with a blinking terracotta cursor (`prefers-reduced-motion` aware).
  - Starter prompt chips, contextual placeholders, and removable active mode pills.
  - Persistent chat history saved in browser `localStorage` with a collapsible, mobile-friendly sidebar.
- **Interactive Demo Video Player (`demo/`)** — self-contained HTML5 animated demo with synchronized voiceover and one-click **16:9** / **9:16** `.webm` video export.

## Project Structure

```text
chatbot_site/
├── backend/
│   ├── main.py                  # FastAPI server + Gemini integration
│   └── .env                     # GEMINI_API_KEY (gitignored, create locally)
├── coffee-buddy/
│   ├── src/App.vue              # Vue 3 chat UI, modes, thinking & typing animations
│   ├── package.json
│   └── ...                      # Vite + TypeScript config
├── demo/
│   ├── coffee-buddy-demo.html   # Animated demo player & .webm exporter
│   ├── voice-data.js            # Packaged base64 voiceover clips
│   └── audio/                   # Source .wav narration clips
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

- **Python 3.10+**
- **Node.js 22.18+** (or 24.12+)
- A **Gemini API key** from [Google AI Studio](https://aistudio.google.com/)

### 1. Set up the Backend (FastAPI)

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install fastapi uvicorn python-dotenv google-genai
```

*(On macOS/Linux, activate the virtual environment with `source venv/bin/activate`.)*

Create `backend/.env` and add your API key (never commit this file):

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

Start the backend server on port `8000`:

```powershell
uvicorn main:app --reload
```

### 2. Set up the Frontend (Vue 3 + Vite)

In a second terminal:

```powershell
cd coffee-buddy
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

> **CORS Note:** `backend/main.py` allows requests from `http://localhost:5173`. If you run Vite on a different port or host, update `allow_origins` in `backend/main.py`.

## API Reference

### `POST /chat`

Request body:

```json
{
  "customer_name": "Adrianne",
  "mode": "paper",
  "messages": [
    { "sender": "user", "text": "me and my team finishes late because we doesnt have plan" }
  ]
}
```

- `customer_name` *(optional)* — user's name for personalization.
- `mode` *(optional)* — one of `"project"`, `"talk"`, `"paper"`, `"time"`, `"coffee"`, or `""` for general chat.
- `messages` — conversation history using `"user"` or `"bot"` senders.

Response body:

```json
{
  "reply": "Try this instead: \"My team and I finished late because we didn't have a plan.\""
}
```

## Demo Video Preview

Open `demo/coffee-buddy-demo.html` in Chrome or Edge (keep `demo/voice-data.js` in the same folder).

- Click **Play with Voice** to preview the 39-second narrated demo.
- Switch between **16:9 Landscape** (1280×720) and **9:16 Vertical** (720×1280).
- Click **Download .webm Video** to record and save the video with voiceover baked in.

## Security

- `.env`, `venv/`, `__pycache__/`, `node_modules/`, and `dist/` are excluded via `.gitignore`.
- Never commit API keys or secrets. If a key is ever pushed publicly, revoke and regenerate it in Google AI Studio.
