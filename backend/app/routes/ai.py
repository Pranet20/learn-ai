from fastapi import APIRouter, Depends, HTTPException
from google import genai
from pydantic import BaseModel, Field

from app.config import GEMINI_API_KEY, GEMINI_MODEL
from app.services.auth_service import current_user

router = APIRouter(dependencies=[Depends(current_user)])
client = genai.Client(api_key=GEMINI_API_KEY, http_options={"timeout": 30000}) if GEMINI_API_KEY else None


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)


@router.post("/chat")
async def chat_with_ai(request: ChatRequest):
    if client is None:
        return {"response": "The tutor is offline. Please try again later.", "available": False}
    try:
        result = await client.aio.models.generate_content(
            model=GEMINI_MODEL,
            contents=request.prompt,
            config={"system_instruction": "You are LearnAI's tutor. Explain concepts clearly and concisely."},
        )
        if result.text:
            return {"response": result.text}
    except Exception:
        raise HTTPException(502, "Tutor unavailable") from None
    raise HTTPException(502, "Tutor returned no text")
