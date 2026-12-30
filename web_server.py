"""Tejam AI v3 — FastAPI Live Bridge (29 agent: Video + Canva/Slayd + PayGuard + Gemini + Telegram)."""
from __future__ import annotations

import os
import pathlib
import shutil
from typing import Optional

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from agents.canva_slides import generate_and_send_slides
from agents.payment_sec import audit_project_payments
from agents.video_sender import generate_and_send_video

load_dotenv()

app = FastAPI(title="Tejam AI Live Bridge v3", version="3.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class CommandRequest(BaseModel):
    prompt: str
    project: str = "Tejam"
    send_to_telegram: bool = True
    voice: str = "uz-UZ-SardorNeural"


async def send_telegram_text(text: str) -> dict:
    token = os.getenv("BOT_TOKEN", "").strip()
    chat_id = os.getenv("ADMIN_TELEGRAM_ID", "").strip()
    if not token or not chat_id:
        return {"sent": False, "error": ".env da BOT_TOKEN yoki ADMIN_TELEGRAM_ID yo'q"}
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.post(url, json={"chat_id": chat_id, "text": text[:3900]})
    data = r.json()
    return {"sent": bool(r.status_code == 200 and data.get("ok")), "error": data.get("description")}


async def call_gemini(prompt: str, project: str) -> Optional[str]:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
    if not key:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    payload = {
        "contents": [{
            "parts": [{
                "text": (
                    f"Sen Tejam AI Studio boshqaruvchisi Maestrosan (29 ta agent). Loyiha: {project}. "
                    f"Foydalanuvchi buyrug'i: {prompt}\nO'zbekcha (lotin), aniq, amaliy va tayyor natija yoz."
                )
            }]
        }]
    }
    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            r = await client.post(url, json=payload)
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return None


@app.get("/")
async def index():
    hub = pathlib.Path("orbital_hub.html")
    if hub.exists():
        return FileResponse(hub)
    return JSONResponse({"status": "running", "message": "orbital_hub.html topilmadi"})


@app.get("/api/health")
async def health():
    ffmpeg_ok = bool(shutil.which("ffmpeg"))
    if not ffmpeg_ok:
        try:
            import imageio_ffmpeg  # type: ignore

            ffmpeg_ok = bool(imageio_ffmpeg.get_ffmpeg_exe())
        except Exception:
            ffmpeg_ok = False
    try:
        import edge_tts  # type: ignore  # noqa: F401

        tts_ok = True
    except Exception:
        tts_ok = False
    try:
        import pptx  # type: ignore  # noqa: F401

        slides_ok = True
    except Exception:
        slides_ok = False

    return {
        "ok": True,
        "agents": 29,
        "telegram_configured": bool(os.getenv("BOT_TOKEN") and os.getenv("ADMIN_TELEGRAM_ID")),
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY")),
        "elevenlabs_configured": bool(os.getenv("ELEVENLABS_API_KEY")),
        "ffmpeg_ready": ffmpeg_ok,
        "edge_tts_ready": tts_ok,
        "slides_ready": slides_ok,
    }


@app.post("/api/command")
async def run_command(req: CommandRequest):
    p = req.prompt.strip()
    low = p.lower()

    # 1. Canva / Slayd / Prezentatsiya (.pptx)
    if any(k in low for k in ["slayd", "canva", "pptx", "prezentatsiya", "taqdimot", "slide", "powerpoint"]):
        try:
            res = await generate_and_send_slides(prompt=p, project=req.project)
            tg_ok = res["telegram"].get("sent")
            msg = (
                f"✅ 5 slaydli .pptx taqdimot yaratildi ({res['size_kb']} KB) va Telegram'ingizga yuborildi!"
                if tg_ok
                else f"⚠️ Slayd yaratildi ({res['file_path']}), Telegram xatosi: {res['telegram'].get('error')}"
            )
            return {
                "ok": True,
                "kind": "slides",
                "title": f"CanvaBot Slayd ({req.project})",
                "filename": pathlib.Path(res["file_path"]).name,
                "content": f"{msg}\n\nFayl: {res['file_path']}",
                "telegram": res["telegram"],
            }
        except Exception as e:
            return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})

    # 2. PRO Video (4 kadr Ken Burns + ElevenLabs/TTS + Telegram)
    if any(k in low for k in ["video", "vd", "reels", "shorts", "reklama", "ovoz", "kino"]):
        try:
            res = await generate_and_send_video(prompt=p, project=req.project, voice=req.voice)
            tg_ok = res["telegram"].get("sent")
            msg = (
                f"✅ PRO MP4 video yaratildi ({res['size_kb']} KB • {res.get('voice_engine')}) va Telegram'ingizga yuborildi!"
                if tg_ok
                else f"⚠️ Video yaratildi ({res['video_path']}), Telegram xatosi: {res['telegram'].get('error')}"
            )
            return {
                "ok": True,
                "kind": "video",
                "title": f"PRO Video ({req.project})",
                "filename": pathlib.Path(res["video_path"]).name,
                "content": f"{msg}\n\nFayl: {res['video_path']}\nOvoz: {res.get('voice_engine')}",
                "telegram": res["telegram"],
            }
        except Exception as e:
            return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})

    # 3. Karta to'lov xavfsizligi
    if any(k in low for k in ["payme", "click", "uzum", "karta", "to'lov", "tolov", "xavfsiz", "audit"]):
        audit = audit_project_payments(".")
        report = (
            f"{audit['summary']}\n\n"
            + ("Ogohlantirishlar:\n" + "\n".join(f"- {x}" for x in audit["findings"]) if audit["findings"] else "Topilgan zaif izlar: 0")
            + "\n\nMajburiy checklist:\n" + "\n".join(f"• {c}" for c in audit["checklist"])
        )
        tg = await send_telegram_text(f"💳 PayGuard Audit ({req.project}):\n\n{report}") if req.send_to_telegram else {"sent": False}
        return {"ok": True, "kind": "payment", "title": f"PayGuard Audit ({req.project})", "filename": "payment_audit.txt", "content": report, "telegram": tg}

    # 4. General -> Live Gemini + Telegram
    ai_text = await call_gemini(p, req.project)
    content = ai_text or f"Buyruq qabul qilindi ({req.project}): {p}"
    tg = await send_telegram_text(f"🤖 Maestro ({req.project}):\n\n{content}") if req.send_to_telegram else {"sent": False}
    return {"ok": True, "kind": "general", "title": f"Maestro Live ({req.project})", "filename": f"{req.project.lower().replace(' ', '_')}_result.md", "content": content, "telegram": tg}
