import asyncio
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from apscheduler.schedulers.asyncio import AsyncIOScheduler

BOT_TOKEN = '8519884227:AAEN9r8cxzHgmBtfdutD3L22VxiSYPz0Foo'

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
scheduler = AsyncIOScheduler()

class ReminderState(StatesGroup):
    type = State()
    text = State()
    time = State()

def get_main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="⏰ Bir martalik kunlik eslatma", callback_data="type_daily")
    builder.button(text="📅 Oylik eslatma", callback_data="type_monthly")
    builder.adjust(1)
    return builder.as_markup()

@dp.message(Command("start"))
async def start_cmd(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "🤖 **Professional Eslatuvchi Bot**\n\nKerakli turini tanlang:",
        reply_markup=get_main_menu(),
        parse_mode="Markdown"
    )

@dp.callback_query(lambda c: c.data in ["type_daily", "type_monthly"])
async def select_type(callback: types.CallbackQuery, state: FSMContext):
    r_type = "kunlik" if callback.data == "type_daily" else "oylik"
    await state.update_data(type=r_type)
    await state.set_state(ReminderState.text)
    
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Bekor qilish", callback_data="cancel")
    
    await callback.message.edit_text(
        "✍️ **Eslatma matnini yozing:**",
        reply_markup=builder.as_markup(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.message(ReminderState.text)
async def process_text(message: types.Message, state: FSMContext):
    await state.update_data(text=message.text.strip())
    await state.set_state(ReminderState.time)
    
    data = await state.get_data()
    r_type = data['type']
    
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Bekor qilish", callback_data="cancel")
    
    if r_type == "kunlik":
        prompt_text = (
            "⏰ **Vaqtni kiriting (Soat:Daqiqa):**\n"
            "Masalan: `14:30` (Bugun yoki ertaga shu vaqt kelganda 1 marta eslatib o'chadi)"
        )
    else:
        prompt_text = (
            "📅 **Kun va vaqtni kiriting (Kun Soat:Daqiqa):**\n"
            "Masalan: `15 14:30` (Har oyning 15-kuni soat 14:30 da)"
        )
        
    await message.answer(prompt_text, reply_markup=builder.as_markup(), parse_mode="Markdown")

@dp.message(ReminderState.time)
async def process_time(message: types.Message, state: FSMContext):
    time_str = message.text.strip()
    data = await state.get_data()
    r_type = data['type']
    text = data['text']
    user_id = message.from_user.id
    
    now = datetime.now()
    
    try:
        if r_type == "kunlik":
            t = datetime.strptime(time_str, "%H:%M").time()
            target_time = datetime.combine(now.date(), t)
            
            # Agar bugungi belgilangan vaqt o'tib ketgan bo'lsa, ertangi kunga belgilaymiz
            if target_time <= now:
                target_time = target_time.replace(day=target_time.day + 1)
                
            # 'date' parametri orqali faqat 1 marta ishlaydigan qilib qo'shamiz
            scheduler.add_job(
                send_notification,
                'date',
                run_date=target_time,
                args=[user_id, text]
            )
            success_msg = f"✅ **Eslatma saqlandi!**\n📌 {text}\n⏰ {target_time.strftime('%Y-%m-%d %H:%M')} da 1 marta eslatib, keyin o'chadi."
            
        else:
            parts = time_str.split()
            day = int(parts[0])
            t = datetime.strptime(parts[1], "%H:%M").time()
            
            if not (1 <= day <= 31):
                raise ValueError("Kun 1-31 oralig'ida bo'lishi kerak")
                
            scheduler.add_job(
                send_notification,
                'cron',
                day=day,
                hour=t.hour,
                minute=t.minute,
                args=[user_id, text]
            )
            success_msg = f"✅ **Oylik eslatma saqlandi!**\n📌 {text}\n📅 Har oyning {day}-kuni soat {parts[1]} da eslatib turaman."
            
        await state.clear()
        builder = InlineKeyboardBuilder()
        builder.button(text="🏠 Asosiy menyu", callback_data="cancel")
        await message.answer(success_msg, reply_markup=builder.as_markup(), parse_mode="Markdown")
        
    except Exception as e:
        err_text = "❌ Format noto'g'ri!\n"
        if r_type == "kunlik":
            err_text += "Quyidagicha yozing: `14:30`"
        else:
            err_text += "Quyidagicha yozing: `15 14:30`"
        await message.answer(err_text, parse_mode="Markdown")

async def send_notification(user_id: int, text: str):
    try:
        await bot.send_message(
            chat_id=user_id,
            text=f"🔔 **ESLATMA!**\n\n👉 **{text}**",
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"Xatolik: {e}")

@dp.callback_query(lambda c: c.data == "cancel")
async def cancel_callback(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "🤖 **Professional Eslatuvchi Bot**\n\nKerakli turini tanlang:",
        reply_markup=get_main_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

async def main():
    scheduler.start()
    await bot.delete_webhook(drop_pending_updates=True)
    print("Professional bot ishga tushdi!")
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())
    