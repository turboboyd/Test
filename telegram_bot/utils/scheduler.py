from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime, time
import pytz
from config import config

from database import async_session, UserRepository, DailyReportRepository, UserRole
from handlers.survey import send_weekly_survey

class NotificationScheduler:
    def __init__(self, bot):
        self.bot = bot
        self.tz = pytz.timezone(config.TIMEZONE)
        self.scheduler = AsyncIOScheduler(timezone=self.tz)
    
    def start(self):
        """Запуск планировщика"""
        # Еженедельный опрос - каждую субботу в 16:30
        self.scheduler.add_job(
            self._send_weekly_survey,
            CronTrigger(day_of_week='sat', hour=16, minute=30, timezone=self.tz),
            id='weekly_survey'
        )
        
        # Напоминания сотрудникам (Пн-Пт в 17:00)
        self.scheduler.add_job(
            self._send_employee_reminders,
            CronTrigger(day_of_week='mon-fri', hour=17, minute=0, timezone=self.tz),
            id='weekday_employee_reminder'
        )
        
        # Напоминания сотрудникам (Сб в 16:00)
        self.scheduler.add_job(
            self._send_employee_reminders,
            CronTrigger(day_of_week='sat', hour=16, minute=0, timezone=self.tz),
            id='saturday_employee_reminder'
        )
        
        # Уведомления админам (Пн-Пт в 18:00)
        self.scheduler.add_job(
            self._send_admin_notifications,
            CronTrigger(day_of_week='mon-fri', hour=18, minute=0, timezone=self.tz),
            id='weekday_admin_notification'
        )
        
        # Уведомления админам (Сб в 17:00)
        self.scheduler.add_job(
            self._send_admin_notifications,
            CronTrigger(day_of_week='sat', hour=17, minute=0, timezone=self.tz),
            id='saturday_admin_notification'
        )
        
        self.scheduler.start()
        print("📅 Планировщик уведомлений запущен")
    
    def stop(self):
        """Остановка планировщика"""
        self.scheduler.shutdown()
    
    async def _send_weekly_survey(self):
        """Отправка еженедельного опроса"""
        await send_weekly_survey(self.bot)
    
    async def _send_employee_reminders(self):
        """Напоминания сотрудникам, которые не отправили отчет"""
        async with async_session() as session:
            user_repo = UserRepository(session)
            report_repo = DailyReportRepository(session)
            
            today = datetime.now(self.tz).date()
            
            # Получаем всех сотрудников
            employees = await user_repo.get_all_employees()
            
            # Получаем ID тех, кто уже отправил отчет
            users_with_reports = await report_repo.get_users_with_reports_today(today)
            
            # Отправляем напоминания тем, кто не отправил
            for emp in employees:
                if emp.id not in users_with_reports:
                    try:
                        await self.bot.send_message(
                            emp.telegram_id,
                            "⏰ <b>Напоминание:</b> рабочий день скоро заканчивается.\n\n"
                            "Пожалуйста, не забудьте отправить отчет о выполненной работе, "
                            "если ещё не сделали этого.",
                            parse_mode="HTML"
                        )
                    except Exception as e:
                        print(f"Ошибка отправки напоминания сотруднику {emp.full_name}: {e}")
    
    async def _send_admin_notifications(self):
        """Уведомления админам о сотрудниках без отчетов"""
        async with async_session() as session:
            user_repo = UserRepository(session)
            report_repo = DailyReportRepository(session)
            
            today = datetime.now(self.tz).date()
            date_str = today.strftime("%d.%m.%Y")
            
            # Получаем всех сотрудников и админов
            employees = await user_repo.get_all_employees()
            admins = await user_repo.get_all_admins()
            
            # Получаем ID тех, кто уже отправил отчет
            users_with_reports = await report_repo.get_users_with_reports_today(today)
            
            # Формируем список тех, кто не отправил
            not_reported = [emp for emp in employees if emp.id not in users_with_reports]
            
            if not_reported:
                names_list = "\n".join([f"• {emp.full_name}" for emp in not_reported])
                message = (
                    f"📋 <b>Отчёты за сегодня ({date_str}):</b>\n\n"
                    f"Следующие сотрудники ещё не отправили отчёт:\n\n{names_list}"
                )
                
                for admin in admins:
                    try:
                        await self.bot.send_message(
                            admin.telegram_id,
                            message,
                            parse_mode="HTML"
                        )
                    except Exception as e:
                        print(f"Ошибка отправки уведомления админу {admin.full_name}: {e}")
