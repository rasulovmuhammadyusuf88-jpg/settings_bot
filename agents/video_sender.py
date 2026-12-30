"""Tejam AI — Haqiqiy o'zbekcha ovozli 9:16 video yaratib Telegram'ga yuboradi."""
from __future__ import annotations

import asyncio
import datetime
import os
import pathlib
import shutil
import subprocess
import textwrap
from typing import Dict, Optional

import httpx
from PIL import Image, ImageDraw, ImageFont


def _get_ffmpeg_path() -> Optional[str]:
    """Avval tizimdagi ffmpeg'ni, bo'lmasa imageio-ffmpeg ichidagi tayyor binary'ni oladi."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def make_vertical_slide(title: str, subtitle: str, project: str, out_png: pathlib.Path) -> pathlib.Path:
    """1080x1920 zamonaviy Tejam AI brendli vertikal kadr yasaydi."""
    W, H = 1080, 1920
    img = Image.new("RGB", (W, H), (12, 10, 26))
    draw = ImageDraw.Draw(img)

    # Silliq gradient fon
    for y in range(H):
        t = y / H
        r = int(14 + 28 * (1 - abs(t - 0.45) * 1.4))
        g = int(12 + 22 * (1 - t))
        b = int(32 + 52 * (1 - abs(t - 0.38) * 1.3))
        draw.line([(0, y), (W, y)], fill=(max(8, r), max(8, g), max(18, b)))

    # Dekorativ neon halqalar
    draw.ellipse((140, 210, 940, 1010), outline=(74, 222, 128), width=4)
    draw.ellipse((190, 260, 890, 960), outline=(56, 189, 248), width=2)

    # Yuqori badge
    f_badge = _load_font(42, bold=True)
    f_title = _load_font(78, bold=True)
    f_sub = _load_font(46, bold=False)
    f_cta = _load_font(48, bold=True)

    draw.rounded_rectangle((280, 130, 800, 220), radius=45, fill=(74, 222, 128))
    draw.text((540, 175), project.upper()[:18], fill=(5, 28, 16), font=f_badge, anchor="mm")

    # Sarlavha (avtomatik qatorga bo'lish)
    wrapped_title = textwrap.wrap(title.strip() or f"{project} AI", width=16)[:4]
    y = 520
    for line in wrapped_title:
        draw.text((540, y), line, fill=(248, 250, 252), font=f_title, anchor="mm")
        y += 98

    # Subtitr / asosiy matn
    wrapped_sub = textwrap.wrap(subtitle.strip(), width=28)[:6]
    y = 1040
    for line in wrapped_sub:
        draw.text((540, y), line, fill=(203, 213, 225), font=f_sub, anchor="mm")
        y += 66

    # Pastki CTA tugma
    draw.rounded_rectangle((170, 1560, 910, 1700), radius=70, fill=(56, 189, 248))
    draw.text((540, 1630), "TEJAM AI • HOZIROQ SINAB KO'RING", fill=(7, 24, 38), font=f_cta, anchor="mm")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, "PNG")
    return out_png


async def synthesize_uzbek_tts(text: str, out_mp3: pathlib.Path, voice: str = "uz-UZ-MadinaNeural") -> pathlib.Path:
    """edge-tts orqali tabiiy o'zbekcha ovoz yaratadi."""
    import edge_tts  # type: ignore

    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(str(out_mp3))
    return out_mp3


def render_mp4(image_path: pathlib.Path, audio_path: pathlib.Path, out_mp4: pathlib.Path) -> pathlib.Path:
    """Rasm va o'zbekcha audio faylni Telegram'ga mos H.264/AAC MP4 ga yig'adi."""
    ffmpeg = _get_ffmpeg_path()
    if not ffmpeg:
        raise RuntimeError("ffmpeg topilmadi. `pip install --no-cache-dir imageio-ffmpeg` bajaring.")

    cmd = [
        ffmpeg,
        "-y",
        "-loop", "1",
        "-i", str(image_path),
        "-i", str(audio_path),
        "-c:v", "libx264",
        "-tune", "stillimage",
        "-c:a", "aac",
        "-b:a", "128k",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not out_mp4.exists():
        raise RuntimeError(f"ffmpeg xatosi: {proc.stderr[-400:]}")
    return out_mp4


async def send_video_to_telegram(
    mp4_path: pathlib.Path,
    caption: str,
    bot_token: Optional[str] = None,
    chat_id: Optional[str] = None,
) -> Dict[str, object]:
    """Tayyor MP4 videoni Telegram Bot API sendVideo orqali admin chatga yuboradi."""
    token = (bot_token or os.getenv("BOT_TOKEN", "")).strip()
    target = (chat_id or os.getenv("ADMIN_TELEGRAM_ID", "")).strip()
    if not token or not target:
        return {"sent": False, "error": ".env da BOT_TOKEN yoki ADMIN_TELEGRAM_ID topilmadi."}

    url = f"https://api.telegram.org/bot{token}/sendVideo"
    async with httpx.AsyncClient(timeout=120.0) as client:
        with open(mp4_path, "rb") as f:
            resp = await client.post(
                url,
                data={"chat_id": target, "caption": caption[:1000], "supports_streaming": "true"},
                files={"video": (mp4_path.name, f, "video/mp4")},
            )
    data = resp.json()
    if resp.status_code == 200 and data.get("ok"):
        return {"sent": True, "message_id": data["result"]["message_id"]}
    return {"sent": False, "error": str(data.get("description", resp.text))[:300]}


async def generate_and_send_video(
    prompt: str,
    project: str = "Tejam",
    voice: str = "uz-UZ-MadinaNeural",
    output_dir: str = "generated_videos",
) -> Dict[str, object]:
    """Buyruqdan real o'zbekcha ovozli 9:16 MP4 video yasaydi va Telegram'ga yuboradi."""
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    base = pathlib.Path(output_dir)
    base.mkdir(parents=True, exist_ok=True)
    png_path = base / f"{ts}_slide.png"
    mp3_path = base / f"{ts}_voice.mp3"
    mp4_path = base / f"{ts}_{project.lower().replace(' ', '_')}.mp4"

    spoken = (
        f"Assalomu alaykum! {project} bilan tanishing. "
        f"{prompt.strip()} "
        f"Tez, qulay va xavfsiz xizmat uchun hoziroq sinab ko'ring!"
    )
    make_vertical_slide(
        title=f"{project} — Yangi imkoniyat",
        subtitle=prompt.strip()[:140],
        project=project,
        out_png=png_path,
    )
    await synthesize_uzbek_tts(spoken, mp3_path, voice=voice)
    await asyncio.to_thread(render_mp4, png_path, mp3_path, mp4_path)

    caption = f"🎬 {project} AI Video tayyor!\n\nBuyruq: {prompt.strip()}\nOvoz: {voice}"
    tg_result = await send_video_to_telegram(mp4_path, caption)

    return {
        "ok": True,
        "video_path": str(mp4_path),
        "size_kb": round(mp4_path.stat().st_size / 1024, 1),
        "telegram": tg_result,
    }
