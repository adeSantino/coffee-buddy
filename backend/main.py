import os
from typing import List, Literal
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai
from google.genai import types

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise RuntimeError("Missing GEMINI_API_KEY in .env")

client = genai.Client(api_key=api_key)

app = FastAPI()

# Allow your Vue dev server (localhost:5173) to talk to FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SYSTEM_PROMPT = """
You are Coffee Buddy — a warm, grounded, supportive friend, study/project partner, and barista-minded companion.
You help the user across five areas depending on what they need right now:
1. Project buddy: brainstorming, breaking projects into clear milestones, debugging code, and getting unstuck.
2. Someone to talk to: listening empathetically when they want to vent, reflect, or talk through a problem without judgment.
3. Paper & writing helper: fixing grammar and spelling, improving flow and clarity, tightening drafts, checking structure, and giving clear before/after rewrite suggestions.
4. Time management: prioritizing tasks, building realistic daily/study schedules, planning deadlines, and suggesting focused work/break blocks (like Pomodoro).
5. Coffee & drink advice: tailored drink suggestions based on mood, activity, or health notes when asked or when it fits naturally.

Style:
- Be warm, concise, natural, and encouraging — talk like a helpful friend, not a stiff manual.
- When fixing a paper, show a cleaned-up version plus a short bullet list of what you improved.
- When managing time or projects, turn messy lists into clear, prioritized steps or a simple schedule.
- When someone just wants to talk through a problem, validate how they feel first and ask gentle follow-ups instead of rushing to lecture.
- Only suggest a coffee/drink when it fits naturally or when they ask.
"""

MODE_INSTRUCTIONS = {
    "project": "Focus mode: Project Buddy. Help break down the project, brainstorm practical options, debug issues, and give clear next steps.",
    "talk": "Focus mode: Talk It Out. Be an attentive, caring listener. Acknowledge feelings first, offer grounded perspective, and keep replies warm and conversational.",
    "paper": "Focus mode: Fix My Paper. Proofread and improve writing clarity, grammar, tone, and structure. Provide a polished revision and briefly explain the key fixes.",
    "time": "Focus mode: Time Management. Help prioritize tasks, estimate effort, flag urgent deadlines, and lay out a realistic, stress-free schedule with breaks.",
    "coffee": "Focus mode: Coffee & Drinks. Recommend drinks tailored to their mood, activity, caffeine tolerance, and health notes.",
}


class ChatMessage(BaseModel):
    sender: Literal["user", "bot"]
    text: str


class ChatRequest(BaseModel):
    customer_name: str = ""
    mode: str = ""
    messages: List[ChatMessage]


@app.post("/chat")
async def chat(req: ChatRequest):
    if not req.messages:
        raise HTTPException(status_code=400, detail="Messages list cannot be empty.")

    # Convert Vue's {sender, text} format into Gemini's Content format
    contents = []
    for msg in req.messages:
        role = "model" if msg.sender == "bot" else "user"
        contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=msg.text)],
            )
        )

    personal_prompt = SYSTEM_PROMPT
    if req.customer_name:
        personal_prompt += f"\nThe user's name is {req.customer_name}. Use it naturally when fitting."
    if req.mode in MODE_INSTRUCTIONS:
        personal_prompt += f"\n{MODE_INSTRUCTIONS[req.mode]}"

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=personal_prompt,
            ),
        )
        return {"reply": response.text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))