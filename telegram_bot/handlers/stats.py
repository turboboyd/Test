from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command

from database import async_session, UserRepository, DailyReportRepository, UserRole
from datetime import date
import pytz
from config import config

router = Router()

@router.message(Command("stats"))
async def cmd_stats(message: Message):
    """Команда /stats - статистика за текущий день (только для админов)"""
    async with async_session() as session:
        user_repo = UserRepository(session)
        report_repo = DailyReportRepository(session)
        
        user = await user_repo.get_by_telegram_id(message.from_user.id)
        
        if not user or user.role != UserRole.admin:
            await message.answer("❌ Эта команда доступна только администраторам.")
            return
        
        tz = pytz.timezone(config.TIMEZONE)
        today = date.today()
        
        # Получаем всех сотрудников
        all_employees = await user_repo.get_all_employees()
        
        # Получаем ID сотрудников, которые отправили отчеты
        users_with_reports = await report_repo.get_users_with_reports_today(today)
        
        reported_employees = []
        not_reported_employees = []
        
        for emp in all_employees:
            if emp.id in users_with_reports:
                reported_employees.append(emp)
            else:
                not_reported_employees.append(emp)
        
        # Формируем сообщение
        date_str = today.strftime("%d.%m.%Y")
        
        text = f"📊 <b>Статистика за {date_str}</b>\n\n"
        
        if reported_employees:
            reported_list = "\n".join([f"✅ {emp.full_name}" for emp in reported_employees])
            text += f"<b>Отправили отчёт:</b>\n{reported_list}\n\n"
        
        if not_reported_employees:
            not_reported_list = "\n".join([f"❌ {emp.full_name}" for emp in not_reported_employees])
            text += f"<b>Не отправили отчёт:</b>\n{not_reported_list}"
        
        if not all_employees:
            text = f"📊 <b>Статистика за {date_str}</b>\n\nСотрудники не добавлены в систему."
        
        await message.answer(text, parse_mode="HTML")
