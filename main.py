import asyncio
import os
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

from agents.registry import AGENTS
from core.orchestrator import TejamOrchestrator
from integrations.existing_bot_router import create_tejam_agents_router

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_TELEGRAM_ID", "5137395017") or 5137395017)

if not BOT_TOKEN:
    raise RuntimeError(".env faylda BOT_TOKEN ko'rsatilmagan!")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
orch = TejamOrchestrator()

# Mavjud /agents, /ai, /ai_pending va Tasdiqlash/Rad etish tugmalari
dp.include_router(create_tejam_agents_router(admin_id=ADMIN_ID))


def is_admin(user_id: int | None) -> bool:
    return bool(user_id and user_id == ADMIN_ID)


def get_ai_menu() -> types.InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🤖 17 ta agent", callback_data="menu:agents")
    builder.button(text="🛡 To'liq audit", callback_data="menu:audit")
    builder.button(text="🧰 Blue Team reja", callback_data="menu:blue")
    builder.button(text="🌐 Log / NetSec", callback_data="menu:netsec")
    builder.button(text="📦 Kutubxonalar", callback_data="menu:deps")
    builder.button(text="⏳ Kutilayotgan tasdiqlar", callback_data="menu:pending")
    builder.adjust(2)
    return builder.as_markup()


def get_approval_kb(action_id: str) -> types.InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Tasdiqlash", callback_data=f"tj_ok:{action_id}")
    builder.button(text="❌ Rad etish", callback_data=f"tj_no:{action_id}")
    builder.adjust(2)
    return builder.as_markup()


async def run_agent_and_send(message: types.Message, prompt: str) -> None:
    res = orch.handle(prompt)
    await message.answer(f"[{res.agent_name}]\n\n{res.text}"[:4000])
    if res.pending_action:
        act = res.pending_action
        await message.answer(
            f"Tasdiqlash kerak: {act.title}\n{act.description}\n\n{act.command_preview[:1200]}",
            reply_markup=get_approval_kb(act.action_id),
        )


@dp.message(Command("start"))
async def start_cmd(message: types.Message):
    if not is_admin(message.from_user.id if message.from_user else None):
        await message.answer("Bu boshqaruv bo'limi faqat Tejam admini uchun.")
        return
    await message.answer(
        "Tejam AI Agents boshqaruv paneli tayyor.\n"
        "Tugmani bosing yoki oddiy o'zbekcha buyruq yozing (/ai shart emas):",
        reply_markup=get_ai_menu(),
    )


@dp.callback_query(F.data.startswith("menu:"))
async def handle_menu(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Ruxsat yo'q", show_alert=True)
        return

    action = callback.data.split(":", 1)[1]
    await callback.answer()

    if action == "agents":
        lines = [f"{i}. {a.name} — {a.role}" for i, a in enumerate(AGENTS.values(), start=1)]
        await callback.message.answer("Tejam 17 ta AI agent:\n\n" + "\n".join(lines))
    elif action == "audit":
        await run_agent_and_send(callback.message, "to'liq audit")
    elif action == "blue":
        await run_agent_and_send(callback.message, "blue team")
    elif action == "netsec":
        await run_agent_and_send(callback.message, "loglarda shubhali IP bormi")
    elif action == "deps":
        await run_agent_and_send(callback.message, "kutubxonalarni tekshir")
    elif action == "pending":
        items = orch.approvals.list_pending()
        if not items:
            await callback.message.answer("Hozir tasdiqlash kutilayotgan amal yo'q.")
            return
        for act in items[:5]:
            await callback.message.answer(
                f"Tasdiqlash kutilmoqda: {act.title}\n{act.description}\n\n{act.command_preview[:1000]}",
                reply_markup=get_approval_kb(act.action_id),
            )


# /ai yozmasdan oddiy o'zbekcha xabar yozsangiz ham ishlaydi
@dp.message(F.text & ~F.text.startswith("/"))
async def handle_free_uzbek(message: types.Message):
    if not is_admin(message.from_user.id if message.from_user else None):
        return
    await run_agent_and_send(message, message.text or "")


async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    print("Tejam AI Agents boti ishga tushdi!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
