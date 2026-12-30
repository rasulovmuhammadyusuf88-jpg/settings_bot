"""
Mavjud aiogram v3 Telegram botingizga 1 qator kod bilan ulash moduli.

Ishlatish (mavjud bot.py ichida):
    from integrations.existing_bot_router import create_tejam_agents_router
    dp.include_router(create_tejam_agents_router(admin_id=SIZNING_TELEGRAM_ID))
"""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

import config
from agents.registry import AGENTS
from core.orchestrator import TejamOrchestrator


def _approval_kb(action_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Tasdiqlash", callback_data=f"tj_ok:{action_id}"),
                InlineKeyboardButton(text="Rad etish", callback_data=f"tj_no:{action_id}"),
            ]
        ]
    )


def create_tejam_agents_router(admin_id: int | None = None) -> Router:
    router = Router(name="tejam_ai_agents")
    orch = TejamOrchestrator()
    allowed_id = admin_id if admin_id is not None else config.ADMIN_TELEGRAM_ID

    def is_admin(uid: int | None) -> bool:
        return bool(allowed_id and uid == allowed_id)

    @router.message(Command("agents"))
    async def cmd_agents(message: Message) -> None:
        if not is_admin(message.from_user.id if message.from_user else None):
            return
        lines = [f"{i}. {a.name} — {a.role}" for i, a in enumerate(AGENTS.values(), start=1)]
        await message.answer("Tejam 15 ta AI agent:\n\n" + "\n".join(lines))

    @router.message(Command("ai_pending"))
    async def cmd_pending(message: Message) -> None:
        if not is_admin(message.from_user.id if message.from_user else None):
            return
        items = orch.approvals.list_pending()
        if not items:
            await message.answer("Hozir tasdiqlash kutilayotgan amal yo'q.")
            return
        for act in items[:5]:
            await message.answer(
                f"Tasdiqlash kutilmoqda: {act.title}\n{act.description}\n\n{act.command_preview[:1000]}",
                reply_markup=_approval_kb(act.action_id),
            )

    @router.message(Command("ai"))
    async def cmd_ai(message: Message) -> None:
        if not is_admin(message.from_user.id if message.from_user else None):
            await message.answer("Bu bo'lim faqat Tejam admini uchun.")
            return
        text = (message.text or "").replace("/ai", "", 1).strip()
        if not text:
            await message.answer(
                "Buyruq yozing. Masalan:\n"
                "/ai tejam kodida xavfsizlik audit qil\n"
                "/ai loglarda shubhali IP bormi\n"
                "/ai supabase rls tekshir\n"
                "/ai kutubxonalarni tekshir"
            )
            return
        res = orch.handle(text)
        await message.answer(f"[{res.agent_name}]\n\n{res.text}"[:4000])
        if res.pending_action:
            act = res.pending_action
            await message.answer(
                f"Tasdiqlash kerak: {act.title}\n{act.description}\n\n{act.command_preview[:1200]}",
                reply_markup=_approval_kb(act.action_id),
            )

    @router.callback_query(F.data.startswith(("tj_ok:", "tj_no:")))
    async def on_approval(callback: CallbackQuery) -> None:
        if not is_admin(callback.from_user.id):
            await callback.answer("Ruxsat yo'q", show_alert=True)
            return
        prefix, action_id = callback.data.split(":", 1)
        result = orch.resolve_approval(action_id, approve=(prefix == "tj_ok"))
        await callback.message.answer(str(result.get("message", "Bajarildi")))
        await callback.answer()

    return router
