"""Tejam AI — Canva/Slayd agenti: real 16:9 PowerPoint (.pptx) yasab Telegram'ga yuboradi."""
from __future__ import annotations

import datetime
import os
import pathlib
from typing import Dict, List, Optional

import httpx
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt


async def _send_doc_to_telegram(file_path: pathlib.Path, caption: str) -> Dict[str, object]:
    token = os.getenv("BOT_TOKEN", "").strip()
    chat_id = os.getenv("ADMIN_TELEGRAM_ID", "").strip()
    if not token or not chat_id:
        return {"sent": False, "error": ".env da BOT_TOKEN yoki ADMIN_TELEGRAM_ID topilmadi."}
    url = f"https://api.telegram.org/bot{token}/sendDocument"
    async with httpx.AsyncClient(timeout=120.0) as client:
        with open(file_path, "rb") as f:
            resp = await client.post(
                url,
                data={"chat_id": chat_id, "caption": caption[:1000]},
                files={"document": (file_path.name, f, "application/vnd.openxmlformats-officedocument.presentationml.presentation")},
            )
    data = resp.json()
    if resp.status_code == 200 and data.get("ok"):
        return {"sent": True, "message_id": data["result"]["message_id"]}
    return {"sent": False, "error": str(data.get("description", resp.text))[:300]}


def _add_dark_bg(slide, prs: Presentation, accent: RGBColor) -> None:
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = RGBColor(12, 10, 26)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), prs.slide_width, Inches(0.12))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()


def build_pptx_deck(title: str, prompt: str, project: str, out_path: pathlib.Path, bullets_by_slide: Optional[List[List[str]]] = None) -> pathlib.Path:
    """Zamonaviy qorong'u dizaynli 5 slaydli 16:9 prezentatsiya (.pptx) yaratadi."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    emerald = RGBColor(74, 222, 128)
    cyan = RGBColor(56, 189, 248)
    violet = RGBColor(167, 139, 250)
    amber = RGBColor(251, 191, 36)

    # Slide 1: Cover
    s1 = prs.slides.add_slide(blank)
    _add_dark_bg(s1, prs, emerald)
    pill = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(1.4), Inches(2.8), Inches(0.55))
    pill.fill.solid()
    pill.fill.fore_color.rgb = emerald
    pill.line.fill.background()
    ptf = pill.text_frame
    ptf.text = project.upper()[:18]
    ptf.paragraphs[0].font.size = Pt(16)
    ptf.paragraphs[0].font.bold = True
    ptf.paragraphs[0].font.color.rgb = RGBColor(6, 26, 15)

    tb = s1.shapes.add_textbox(Inches(0.9), Inches(2.3), Inches(11.4), Inches(2.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(50)
    p.font.bold = True
    p.font.color.rgb = RGBColor(248, 250, 252)

    sub = s1.shapes.add_textbox(Inches(0.9), Inches(4.5), Inches(10.5), Inches(1.2))
    stf = sub.text_frame
    stf.word_wrap = True
    sp = stf.paragraphs[0]
    sp.text = prompt.strip()[:160]
    sp.font.size = Pt(22)
    sp.font.color.rgb = RGBColor(203, 213, 225)

    # Content slides (Slides 2..5)
    slides_data = [
        ("Muammo va Imkoniyat", cyan, bullets_by_slide[0] if bullets_by_slide else [
            "Foydalanuvchilar eng qulay va arzon taklifni tez topishga qiynaladi.",
            f"{project} barcha muhim jarayonlarni bir joyda avtomatlashtiradi.",
            "Tezkor qidiruv, shaffof narxlar va qulay mobil interfeys.",
        ]),
        ("Asosiy Yechim va Dizayn", violet, bullets_by_slide[1] if bullets_by_slide and len(bullets_by_slide) > 1 else [
            "Zamonaviy 3D / glassmorphism uslubidagi veb va mobil tajriba.",
            "29 ta AI agent: kod, dizayn, video, slayd va xavfsizlik nazorati.",
            "Telegram bot orqali bir tugma bilan boshqaruv va bildirishnomalar.",
        ]),
        ("Xavfsizlik va Ishonchlilik", emerald, bullets_by_slide[2] if bullets_by_slide and len(bullets_by_slide) > 2 else [
            "Karta ma'lumotlari (PAN / CVV / PIN) bazada saqlanmaydi.",
            "Payme / Click / Uzum webhooklari HMAC-SHA256 bilan tekshiriladi.",
            "Supabase RLS va backend summa tekshiruvi yoqilgan.",
        ]),
        ("Keyingi Qadamlar", amber, bullets_by_slide[3] if bullets_by_slide and len(bullets_by_slide) > 3 else [
            "Beta versiyani sinovdan o'tkazish va foydalanuvchi fikrini yig'ish.",
            "Kunlik reklama videolari (Reels/Shorts) va SEO kampaniyasi.",
            "Play Market va 24/7 bulutli serverga joylash.",
        ]),
    ]
    for idx, (heading, acc, pts) in enumerate(slides_data, start=2):
        sl = prs.slides.add_slide(blank)
        _add_dark_bg(sl, prs, acc)

        ht = sl.shapes.add_textbox(Inches(0.9), Inches(0.8), Inches(11.4), Inches(1.0))
        hf = ht.text_frame
        hp = hf.paragraphs[0]
        hp.text = f"0{idx}  •  {heading}"
        hp.font.size = Pt(34)
        hp.font.bold = True
        hp.font.color.rgb = acc

        card = sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(2.0), Inches(11.5), Inches(4.5))
        card.fill.solid()
        card.fill.fore_color.rgb = RGBColor(22, 18, 42)
        card.line.color.rgb = acc

        bt = sl.shapes.add_textbox(Inches(1.35), Inches(2.45), Inches(10.6), Inches(3.8))
        bf = bt.text_frame
        bf.word_wrap = True
        for bi, line in enumerate(pts):
            bp = bf.paragraphs[0] if bi == 0 else bf.add_paragraph()
            bp.text = f"▸  {line}"
            bp.font.size = Pt(22)
            bp.space_after = Pt(20)
            bp.font.color.rgb = RGBColor(241, 245, 249)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))
    return out_path


async def generate_and_send_slides(prompt: str, project: str = "Tejam", output_dir: str = "generated_slides") -> Dict[str, object]:
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = pathlib.Path(output_dir) / f"{ts}_{project.lower().replace(' ', '_')}_slides.pptx"
    title = f"{project} — Taqdimot"
    build_pptx_deck(title=title, prompt=prompt, project=project, out_path=out_path)
    tg = await _send_doc_to_telegram(out_path, f"📊 {project} Slayd (.pptx) tayyor!\n\nBuyruq: {prompt.strip()}")
    return {
        "ok": True,
        "file_path": str(out_path),
        "size_kb": round(out_path.stat().st_size / 1024, 1),
        "telegram": tg,
    }
