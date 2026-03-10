import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import config
from database import init_db, async_session, UserRepository, UserRole
from handlers import employee_router, admin_router, survey_router, stats_router
from utils import NotificationScheduler

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def create_initial_admin():
    """Создание начального администратора из .env"""
    async with async_session() as session:
        user_repo = UserRepository(session)
        
        # Проверяем, есть ли уже админ
        existing = await user_repo.get_by_telegram_id(config.ADMIN_TELEGRAM_ID)
        
        if not existing and config.ADMIN_TELEGRAM_ID != 0:
            await user_repo.create(
                telegram_id=config.ADMIN_TELEGRAM_ID,
                full_name=config.ADMIN_FULL_NAME,
                role=UserRole.admin
            )
            logger.info(f"Создан начальный администратор: {config.ADMIN_FULL_NAME}")

async def main():
    # Инициализация БД
    await init_db()
    logger.info("База данных инициализирована")
    
    # Создание начального админа
    await create_initial_admin()
    
    # Инициализация бота
    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # Инициализация диспетчера
    dp = Dispatcher(storage=MemoryStorage())
    
    # Регистрация роутеров
    dp.include_router(employee_router)
    dp.include_router(admin_router)
    dp.include_router(survey_router)
    dp.include_router(stats_router)
    
    # Запуск планировщика уведомлений
    scheduler = NotificationScheduler(bot)
    scheduler.start()
    
    logger.info("Бот запущен")
    
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.stop()
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
