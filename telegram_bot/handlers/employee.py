from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import async_session, UserRepository, ObjectRepository, DailyReportRepository, UserRole
from keyboards import (
    get_employee_main_menu, 
    get_admin_main_menu, 
    get_objects_keyboard,
    get_back_keyboard,
    get_confirm_report_keyboard,
    get_report_success_keyboard,
    get_done_photos_keyboard
)
from services import google_drive_service
from datetime import datetime
import pytz
from config import config

router = Router()

class ReportStates(StatesGroup):
    waiting_for_object = State()
    waiting_for_photos = State()
    waiting_for_description = State()
    waiting_for_confirmation = State()

WELCOME_TEXT = """
🏗 <b>Бот для отчётов сотрудников</b>

Этот бот предназначен для автоматизации сбора отчётов о выполненных работах. 
Вы можете отправить фото и описание выполненных работ, и они автоматически сохранятся в Google Drive.
"""

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    async with async_session() as session:
        user_repo = UserRepository(session)
        user = await user_repo.get_by_telegram_id(message.from_user.id)
        
        if not user:
            await message.answer("🚫 Доступ запрещён. Обратитесь к администратору.")
            return
        
        if user.role == UserRole.admin:
            await message.answer(
                f"{WELCOME_TEXT}\n\n👋 Добро пожаловать, <b>{user.full_name}</b>!\nВы вошли как <b>Администратор</b>.",
                reply_markup=get_admin_main_menu(),
                parse_mode="HTML"
            )
        else:
            await message.answer(
                f"{WELCOME_TEXT}\n\n👋 Добро пожаловать, <b>{user.full_name}</b>!",
                reply_markup=get_employee_main_menu(),
                parse_mode="HTML"
            )

@router.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    async with async_session() as session:
        user_repo = UserRepository(session)
        user = await user_repo.get_by_telegram_id(callback.from_user.id)
        
        if user.role == UserRole.admin:
            await callback.message.edit_text(
                "🏠 Главное меню администратора",
                reply_markup=get_admin_main_menu()
            )
        else:
            await callback.message.edit_text(
                "🏠 Главное меню",
                reply_markup=get_employee_main_menu()
            )
    await callback.answer()

@router.callback_query(F.data == "create_report")
async def create_report(callback: CallbackQuery, state: FSMContext):
    async with async_session() as session:
        obj_repo = ObjectRepository(session)
        objects = await obj_repo.get_all()
        
        if not objects:
            await callback.message.edit_text(
                "❌ Нет доступных объектов. Обратитесь к администратору.",
                reply_markup=get_back_keyboard()
            )
            await callback.answer()
            return
        
        await state.set_state(ReportStates.waiting_for_object)
        await callback.message.edit_text(
            "📍 Выберите объект, на котором выполнялись работы:",
            reply_markup=get_objects_keyboard(objects)
        )
    await callback.answer()

@router.callback_query(F.data.startswith("select_object:"), ReportStates.waiting_for_object)
async def select_object(callback: CallbackQuery, state: FSMContext):
    object_id = int(callback.data.split(":")[1])
    
    async with async_session() as session:
        obj_repo = ObjectRepository(session)
        obj = await obj_repo.get_by_id(object_id)
        
        if not obj:
            await callback.answer("❌ Объект не найден", show_alert=True)
            return
        
        await state.update_data(object_id=object_id, object_name=obj.name, photos=[])
        await state.set_state(ReportStates.waiting_for_photos)
        
        await callback.message.edit_text(
            f"📸 Отправьте до 10 фото, подтверждающих выполнение работ.\n\n"
            f"📍 Объект: <b>{obj.name}</b>\n\n"
            f"После загрузки всех фото нажмите кнопку «✅ Готово, продолжить»",
            reply_markup=get_done_photos_keyboard(),
            parse_mode="HTML"
        )
    await callback.answer()

@router.message(ReportStates.waiting_for_photos, F.photo)
async def receive_photo(message: Message, state: FSMContext):
    data = await state.get_data()
    photos = data.get("photos", [])
    
    if len(photos) >= 10:
        await message.answer("❌ Максимум 10 фото. Нажмите «✅ Готово, продолжить» для продолжения.")
        return
    
    # Берем фото в лучшем качестве
    photo = message.photo[-1]
    photos.append(photo.file_id)
    await state.update_data(photos=photos)
    
    await message.answer(
        f"✅ Фото {len(photos)}/10 загружено.\n\n"
        f"Отправьте ещё фото или нажмите «✅ Готово, продолжить»",
        reply_markup=get_done_photos_keyboard()
    )

@router.message(ReportStates.waiting_for_photos, ~F.photo)
async def wrong_content_for_photo(message: Message):
    await message.answer(
        "❌ Пожалуйста, отправьте именно фотографию.\n\n"
        "После загрузки фото нажмите «✅ Готово, продолжить»",
        reply_markup=get_done_photos_keyboard()
    )

@router.callback_query(F.data == "photos_done", ReportStates.waiting_for_photos)
async def photos_done(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    photos = data.get("photos", [])
    
    if not photos:
        await callback.answer("❌ Необходимо загрузить хотя бы одно фото", show_alert=True)
        return
    
    await state.set_state(ReportStates.waiting_for_description)
    await callback.message.edit_text(
        f"📝 Введите текстовое описание выполненных работ\n"
        f"(например, \"Смонтировано 20 смесителей квартиры - 2402, 2403, 2404\"):\n\n"
        f"📷 Загружено фото: {len(photos)}",
        reply_markup=get_back_keyboard()
    )
    await callback.answer()

@router.message(ReportStates.waiting_for_description, F.text)
async def receive_description(message: Message, state: FSMContext):
    description = message.text
    await state.update_data(description=description)
    await state.set_state(ReportStates.waiting_for_confirmation)
    
    data = await state.get_data()
    photos_count = len(data.get("photos", []))
    
    await message.answer(
        f"📋 <b>Проверьте данные:</b>\n\n"
        f"📍 Объект: <b>{data['object_name']}</b>\n"
        f"📸 Фото: {photos_count} шт.\n"
        f"📝 Описание: {description}\n\n"
        f"Подтверждаете отправку?",
        reply_markup=get_confirm_report_keyboard(),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "confirm_report", ReportStates.waiting_for_confirmation)
async def confirm_report(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("⏳ Отчёт сохраняется... Пожалуйста, подождите.")
    
    data = await state.get_data()
    tz = pytz.timezone(config.TIMEZONE)
    now = datetime.now(tz)
    current_date = now.date()
    current_time = now.strftime("%H-%M")
    
    async with async_session() as session:
        user_repo = UserRepository(session)
        report_repo = DailyReportRepository(session)
        
        user = await user_repo.get_by_telegram_id(callback.from_user.id)
        
        # Проверяем, есть ли уже отчет за сегодня
        existing_report = await report_repo.get_by_user_object_date(
            user.id, data['object_id'], current_date
        )
        
        try:
            if existing_report:
                # Обновляем существующий отчет
                employee_folder_id = existing_report.drive_folder_id
                spreadsheet_id = existing_report.sheet_file_id
                row_number = existing_report.sheet_row_number
                
                # Загружаем фото
                for i, photo_id in enumerate(data['photos']):
                    file = await callback.bot.get_file(photo_id)
                    file_data = await callback.bot.download_file(file.file_path)
                    filename = f"{current_time}_{i+1}.jpg"
                    google_drive_service.upload_photo(employee_folder_id, file_data.read(), filename)
                
                # Обновляем описание (накопительно)
                time_str = now.strftime("%H:%M")
                new_description = f"{existing_report.description_cache}\n{time_str} — {data['description']}"
                
                google_drive_service.update_description_in_sheet(spreadsheet_id, row_number, new_description)
                await report_repo.update_description(existing_report.id, new_description)
                
            else:
                # Создаем новый отчет
                _, _, spreadsheet_id, employee_folder_id = google_drive_service.get_folder_structure(
                    data['object_name'], current_date, user.full_name
                )
                
                # Загружаем фото
                for i, photo_id in enumerate(data['photos']):
                    file = await callback.bot.get_file(photo_id)
                    file_data = await callback.bot.download_file(file.file_path)
                    filename = f"{current_time}_{i+1}.jpg"
                    google_drive_service.upload_photo(employee_folder_id, file_data.read(), filename)
                
                # Добавляем запись в Excel
                folder_link = google_drive_service.get_folder_link(employee_folder_id)
                time_str = now.strftime("%H:%M")
                description_with_time = f"{time_str} — {data['description']}"
                
                row_number = google_drive_service.add_report_to_sheet(
                    spreadsheet_id, user.full_name, folder_link, description_with_time
                )
                
                # Сохраняем в БД
                await report_repo.create(
                    user_id=user.id,
                    object_id=data['object_id'],
                    report_date=current_date,
                    drive_folder_id=employee_folder_id,
                    sheet_file_id=spreadsheet_id,
                    sheet_row_number=row_number,
                    description=description_with_time
                )
            
            await callback.message.edit_text(
                "✅ Готово! Отчёт зафиксирован. Спасибо!",
                reply_markup=get_report_success_keyboard()
            )
            
        except Exception as e:
            await callback.message.edit_text(
                f"❌ Ошибка при сохранении отчёта: {str(e)}\n\nПопробуйте ещё раз.",
                reply_markup=get_back_keyboard()
            )
    
    await state.clear()
    await callback.answer()

@router.callback_query(F.data == "restart_report")
async def restart_report(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    
    async with async_session() as session:
        obj_repo = ObjectRepository(session)
        objects = await obj_repo.get_all()
        
        await state.set_state(ReportStates.waiting_for_object)
        await callback.message.edit_text(
            "📍 Выберите объект, на котором выполнялись работы:",
            reply_markup=get_objects_keyboard(objects)
        )
    await callback.answer()
