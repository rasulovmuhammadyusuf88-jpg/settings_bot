"""Tejam AI Pro Video Maker v2 — 4-kadrli Ken Burns kino effekti + ElevenLabs TTS + Telegram."""
from __future__ import annotations

import asyncio
import datetime
import math
import os
import pathlib
import shutil
import struct
import subprocess
import textwrap
import wave
from typing import Dict, List, Optional

import httpx
from PIL import Image, ImageDraw, ImageFont


def _get_ffmpeg_path() -> Optional[str]:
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


def _create_scene_frame(
    badge: str,
    headline: str,
    subtext: str,
    accent: tuple[int, int, int],
    bg_photo: Optional[pathlib.Path],
    out_png: pathlib.Path,
) -> pathlib.Path:
    """1080x1920 kino uslubidagi zamonaviy kadr yasaydi (assets/ rasmi bo'lsa fonga qo'yadi)."""
    W, H = 1080, 1920
    if bg_photo and bg_photo.exists():
        img = Image.open(bg_photo).convert("RGB")
        # Crop/cover to 1080x1920
        iw, ih = img.size
        scale = max(W / iw, H / ih)
        img = img.resize((int(iw * scale), int(ih * scale)), Image.Resampling.LANCZOS)
        left = (img.width - W) // 2
        top = (img.height - H) // 2
        img = img.crop((left, top, left + W, top + H))
        overlay = Image.new("RGBA", (W, H), (8, 6, 18, 165))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    else:
        img = Image.new("RGB", (W, H), (10, 8, 22))
        d0 = ImageDraw.Draw(img)
        for y in range(H):
            t = y / H
            r = int(10 + accent[0] * 0.14 * (1 - abs(t - 0.35) * 1.4))
            g = int(9 + accent[1] * 0.12 * (1 - abs(t - 0.5) * 1.2))
            b = int(24 + accent[2] * 0.18 * (1 - abs(t - 0.4) * 1.3))
            d0.line([(0, y), (W, y)], fill=(max(6, min(255, r)), max(6, min(255, g)), max(14, min(255, b))))

    draw = ImageDraw.Draw(img)
    # Kino ramka & yorug' doiralar
    draw.ellipse((110, 260, 970, 1120), outline=accent, width=4)
    draw.ellipse((180, 330, 900, 1050), outline=(255, 255, 255), width=1)
    # Glass card
    draw.rounded_rectangle((70, 560, 1010, 1340), radius=48, fill=(16, 13, 32), outline=accent, width=3)

    f_badge = _load_font(40, bold=True)
    f_head = _load_font(82, bold=True)
    f_sub = _load_font(48, bold=False)

    draw.rounded_rectangle((240, 150, 840, 240), radius=45, fill=accent)
    draw.text((540, 195), badge.upper()[:20], fill=(8, 12, 18), font=f_badge, anchor="mm")

    y = 740
    for line in textwrap.wrap(headline, width=15)[:3]:
        draw.text((540, y), line, fill=(248, 250, 252), font=f_head, anchor="mm")
        y += 102

    y += 45
    for line in textwrap.wrap(subtext, width=26)[:4]:
        draw.text((540, y), line, fill=(203, 213, 225), font=f_sub, anchor="mm")
        y += 68

    # Pastki kino chiziq (letterbox look)
    draw.rectangle((0, 0, W, 54), fill=(0, 0, 0))
    draw.rectangle((0, H - 54, W, H), fill=(0, 0, 0))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, "PNG")
    return out_png


def _make_soft_ambient_wav(duration_sec: float, out_wav: pathlib.Path, sr: int = 44100) -> pathlib.Path:
    """Yengil fon musiqasi (mualliflik huquqisiz ambient chord)."""
    n_samples = int(max(3.0, duration_sec) * sr)
    freqs = (110.0, 164.81, 220.0, 261.63)  # Am7 yumshoq akkord
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for i in range(n_samples):
            t = i / sr
            fade = min(1.0, t / 0.8, (duration_sec - t) / 1.0)
            s = sum(math.sin(2.0 * math.pi * f * t) for f in freqs) / len(freqs)
            pulse = 0.72 + 0.28 * math.sin(2.0 * math.pi * 0.5 * t)
            val = int(max(-1.0, min(1.0, s * pulse * max(0.0, fade) * 0.14)) * 32767)
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))
    return out_wav


def _get_media_duration(ffmpeg: str, path: pathlib.Path) -> float:
    proc = subprocess.run([ffmpeg, "-i", str(path)], capture_output=True, text=True, check=False)
    for line in proc.stderr.splitlines():
        if "Duration:" in line:
            try:
                part = line.split("Duration:")[1].split(",")[0].strip()
                h, m, s = part.split(":")
                return float(h) * 3600 + float(m) * 60 + float(s)
            except Exception:
                pass
    return 10.0


async def synthesize_elevenlabs_tts(text: str, out_mp3: pathlib.Path) -> Optional[str]:
    """Agar .env da ELEVENLABS_API_KEY bo'lsa, ElevenLabs multilingual v2 ovoz yaratadi."""
    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        return None
    # Default warm multilingual voice (Rachel / Antoni / user custom voice ID)
    voice_id = os.getenv("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB").strip()
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"}
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.45, "similarity_boost": 0.78, "style": 0.35},
    }
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            r = await client.post(url, headers=headers, json=payload)
        if r.status_code == 200 and len(r.content) > 1000:
            out_mp3.write_bytes(r.content)
            return f"elevenlabs:{voice_id}"
    except Exception:
        pass
    return None


async def synthesize_voice(text: str, out_mp3: pathlib.Path, fallback_voice: str = "uz-UZ-SardorNeural") -> str:
    """Avval ElevenLabs'ni ishlatadi; kalit bo'lmasa edge-tts (tuning bilan) ishlaydi."""
    used = await synthesize_elevenlabs_tts(text, out_mp3)
    if used:
        return used

    import edge_tts  # type: ignore

    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(text=text, voice=fallback_voice, rate="+6%", pitch="-2Hz")
    await communicate.save(str(out_mp3))
    return f"edge-tts:{fallback_voice}"


def render_cinematic_mp4(
    scene_pngs: List[pathlib.Path],
    voice_mp3: pathlib.Path,
    ambient_wav: pathlib.Path,
    out_mp4: pathlib.Path,
) -> pathlib.Path:
    """4 ta kadrga Ken Burns zoom/pan + fade + fon musiqa + ovoz qo'shib MP4 yig'adi."""
    ffmpeg = _get_ffmpeg_path()
    if not ffmpeg:
        raise RuntimeError("ffmpeg topilmadi. `pip install --no-cache-dir imageio-ffmpeg` bajaring.")

    total_dur = max(6.0, _get_media_duration(ffmpeg, voice_mp3) + 0.6)
    per_scene = total_dur / len(scene_pngs)
    fps = 25
    frames = max(25, int(per_scene * fps))

    # Har bir kadrni alohida silliq Ken Burns clip qilamiz
    clip_paths: List[pathlib.Path] = []
    for idx, img in enumerate(scene_pngs):
        clip = out_mp4.parent / f"_clip_{idx}.mp4"
        zoom_expr = "min(zoom+0.0014,1.14)" if idx % 2 == 0 else "if(eq(on,1),1.14,max(1.0,zoom-0.0014))"
        vf = (
            f"zoompan=z='{zoom_expr}':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps={fps},"
            f"fade=t=in:st=0:d=0.45,fade=t=out:st={max(0.5, per_scene-0.45):.2f}:d=0.45,format=yuv420p"
        )
        cmd = [
            ffmpeg, "-y", "-i", str(img),
            "-vf", vf,
            "-t", f"{per_scene:.2f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-an",
            str(clip),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"clip {idx} xato: {proc.stderr[-300:]}")
        clip_paths.append(clip)

    # Cliplash ro'yxatini concat qilib, ovoz + ambient musiqani aralashtiramiz
    concat_file = out_mp4.parent / "_concat.txt"
    concat_file.write_text("\n".join(f"file '{c.resolve().as_posix()}'" for c in clip_paths), encoding="utf-8")

    cmd_final = [
        ffmpeg, "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-i", str(voice_mp3),
        "-i", str(ambient_wav),
        "-filter_complex", "[1:a]volume=1.35[v];[2:a]volume=0.22[m];[v][m]amix=inputs=2:duration=first:dropout_transition=2[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
        "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.run(cmd_final, capture_output=True, text=True, check=False)
    for c in clip_paths:
        c.unlink(missing_ok=True)
    concat_file.unlink(missing_ok=True)
    if proc.returncode != 0 or not out_mp4.exists():
        raise RuntimeError(f"final mux xato: {proc.stderr[-350:]}")
    return out_mp4


async def send_video_to_telegram(mp4_path: pathlib.Path, caption: str) -> Dict[str, object]:
    token = os.getenv("BOT_TOKEN", "").strip()
    target = os.getenv("ADMIN_TELEGRAM_ID", "").strip()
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
    voice: str = "uz-UZ-SardorNeural",
    output_dir: str = "generated_videos",
) -> Dict[str, object]:
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    base = pathlib.Path(output_dir)
    base.mkdir(parents=True, exist_ok=True)

    # Agar assets/ papkasida foydalanuvchi rasmlari bo'lsa, avtomatik kadr foni qilamiz!
    assets_dir = pathlib.Path("assets")
    photos = sorted(
        [p for p in assets_dir.glob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}]
    ) if assets_dir.exists() else []

    scenes_spec = [
        (project, "Tez va arzon xarid!", "Pul ham, vaqt ham yoningizda qoladi.", (74, 222, 128)),
        ("IMKONIYAT", prompt.strip()[:42], "Hozirgi eng qulay takliflar bir joyda.", (56, 189, 248)),
        ("NEGA BIZ?", "Tez • Sifatli • Xavfsiz", "Minglab foydalanuvchilar tanlovi.", (167, 139, 250)),
        ("HOZIROQ", "Sinab ko'ring!", "Havola profil ostida — Tejam AI", (251, 191, 36)),
    ]
    pngs: List[pathlib.Path] = []
    for i, (badge, head, sub, acc) in enumerate(scenes_spec):
        photo = photos[i % len(photos)] if photos else None
        pngs.append(_create_scene_frame(badge, head, sub, acc, photo, base / f"{ts}_s{i}.png"))

    spoken = (
        f"Pul va vaqtingizni tejashning eng oson yo'lini bilasizmi? "
        f"{project} bilan {prompt.strip()} "
        f"Eng qulay takliflar, tez xizmat va xavfsiz to'lovlar — hammasi bir joyda. "
        f"Hoziroq sinab ko'ring!"
    )
    mp3_path = base / f"{ts}_voice.mp3"
    engine_used = await synthesize_voice(spoken, mp3_path, fallback_voice=voice)

    ffmpeg = _get_ffmpeg_path()
    dur = _get_media_duration(ffmpeg, mp3_path) if ffmpeg else 12.0
    wav_path = _make_soft_ambient_wav(dur + 1.0, base / f"{ts}_bgm.wav")
    mp4_path = base / f"{ts}_{project.lower().replace(' ', '_')}_pro.mp4"

    await asyncio.to_thread(render_cinematic_mp4, pngs, mp3_path, wav_path, mp4_path)

    caption = f"🎬 {project} PRO Video (4 kadr • Ken Burns)\n🎙 Ovoz: {engine_used}\n\n{prompt.strip()}"
    tg = await send_video_to_telegram(mp4_path, caption)
    return {
        "ok": True,
        "video_path": str(mp4_path),
        "voice_engine": engine_used,
        "size_kb": round(mp4_path.stat().st_size / 1024, 1),
        "telegram": tg,
    }
