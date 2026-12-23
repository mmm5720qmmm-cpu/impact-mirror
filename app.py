import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import httpx

app = FastAPI(title="ImpactMirror API - محمود محمد حسين السيد")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST"],
    allow_headers=["*"],
)


class DecisionRequest(BaseModel):
    decision: str = Field(..., min_length=3, max_length=600)
    owner: str = Field(default="محمود محمد حسين السيد", max_length=120)


@app.post("/api/analyze")
async def analyze_decision(payload: DecisionRequest):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {
            "owner": payload.owner,
            "analysis": (
                "وضع تجريبي (لم يُضبط GEMINI_API_KEY):\n"
                f"القرار: {payload.decision}\n"
                "1) حدد أكبر مخاطرة قبل الصرف.\n"
                "2) اختبر الفكرة بأقل تكلفة لمدة أسبوع.\n"
                "3) ضع شرطاً واضحاً للتراجع."
            ),
        }

    prompt = (
        "أنت مساعد تحليلي مختصر ومحايد باللغة العربية. "
        "حلل القرار التالي في 3 نقاط عملية (مخاطرة، اختبار سريع، معيار تراجع) "
        "مع تنويه أن التحليل إرشادي:\n"
        f"{payload.decision}"
    )

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash:generateContent?key={api_key}"
    )

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(
            url,
            json={"contents": [{"parts": [{"text": prompt}]}]},
        )

    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail="فشل الاتصال بخدمة الذكاء الاصطناعي")

    data = resp.json()
    try:
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError):
        text = "تعذر استخراج رد من النموذج."

    return {"owner": payload.owner, "analysis": text}
