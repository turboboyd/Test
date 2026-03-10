from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import async_session, UserRepository, ObjectRepository, UserRole
from keyboards import (
    get_admin_main_menu,
    get_objects_management_keyboard,
    get_employees_management_keyboard,
    get_objects_for_delete_keyboard,
    get_employees_for_delete_keyboard,
    get_confirm_delete_object_keyboard,
    get_confirm_delete_employee_keyboard,
    get_back_keyboard
)

router = Router()

class AdminStates(StatesGroup):
    waiting_for_object_name = State()
    waiting_for_employee_name = State()
    waiting_for_employee_telegram_id = State()

# Проверка админских прав
async def is_admin(telegram_id: int) -> bool:
    async with async_session() as session:
        user_repo = UserRepository(session)
        user = await user_repo.get_by_telegram_id(telegram_id)
        return user and user.role == UserRole.admin

# === УПРАВЛЕНИЕ ОБЪЕКТАМИ ===

@router.callback_query(F.data == "manage_objects")
async def manage_objects(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return
    
    await callback.message.edit_text(
        "🏢 <b>Управление объектами</b>\n\nЧто вы хотите сделать?",
        reply_markup=get_objects_management_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "add_object")
async def add_object(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return
    
    await state.set_state(AdminStates.waiting_for_object_name)
    await callback.message.edit_text(
        "🏗 <b>Добавление объекта</b>\n\nВведите название объекта:",
        reply_markup=get_back_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(AdminStates.waiting_for_object_name, F.text)
async def process_object_name(message: Message, state: FSMContext):
    object_name = message.text.strip()
    
    async with async_session() as session:
        obj_repo = ObjectRepository(session)
        
        existing = await obj_repo.get_by_name(object_name)
        if existing:
            await message.answer(
                "⚠️ Объект с таким названием уже есть.",
                reply_markup=get_objects_management_keyboard()
            )
            await state.clear()
            return
        
        await obj_repo.create(object_name)
        await message.answer(
            f"✅ Объект \"<b>{object_name}</b>\" добавлен.",
            reply_markup=get_objects_management_keyboard(),
            parse_mode="HTML"
        )
    
    await state.clear()

@router.callback_query(F.data == "delete_object")
async def delete_object(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return
    
    async with async_session() as session:
        obj_repo = ObjectRepository(session)
        objects = await obj_repo.get_all()
        
        if not objects:
            await callback.message.edit_text(
                "📋 Список объектов пуст.",
                reply_markup=get_objects_management_keyboard()
            )
            await callback.answer()
            return
        
        await callback.message.edit_text(
            "🗑 <b>Удаление объекта</b>\n\nВыберите объект для удаления:",
            reply_markup=get_objects_for_delete_keyboard(objects),
            parse_mode="HTML"
        )
    await callback.answer()

@router.callback_query(F.data.startswith("del_obj:"))
async def confirm_delete_object(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return
    
    object_id = int(callback.data.split(":")[1])
    
    async with async_session() as session:
        obj_repo = ObjectRepository(session)
        obj = await obj_repo.get_by_id(object_id)
        
        if not obj:
            await callback.answer("❌ Объект не найден", show_alert=True)
            return
        
        await callback.message.edit_text(
            f"🗑 Вы действительно хотите удалить объект \"<b>{obj.name}</b>\"?\n\n"
            f"Все связанные данные (история отчётов) останутся в Google Drive, "
            f"но объект пропадёт из списка для выбора сотрудниками.",
            reply_markup=get_confirm_delete_object_keyboard(object_id),
            parse_mode="HTML"
        )
    await callback.answer()

@router.callback_query(F.data.startswith("confirm_del_obj:"))
async def do_delete_object(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return
    
    object_id = int(callback.data.split(":")[1])
    
    async with async_session() as session:
        obj_repo = ObjectRepository(session)
        await obj_repo.delete(object_id)
        
        await callback.message.edit_text(
            "✅ Объект удалён.",
            reply_markup=get_objects_management_keyboard()
        )
    await callback.answer()

@router.callback_query(F.data == "list_objects")
async def list_objects(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return
    
    async with async_session() as session:
        obj_repo = ObjectRepository(session)
        objects = await obj_repo.get_all()
        
        if not objects:
            text = "📋 Список объектов пуст."
        else:
            objects_list = "\n".join([f"• {obj.name}" for obj in objects])
            text = f"📋 <b>Список объектов:</b>\n\n{objects_list}"
        
        await callback.message.edit_text(
            text,
            reply_markup=get_objects_management_keyboard(),
            parse_mode="HTML"
        )
    await callback.answer()

# === УПРАВЛЕНИЕ СОТРУДНИКАМИ ===

@router.callback_query(F.data == "manage_employees")
async def manage_employees(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return
    
    await callback.message.edit_text(
        "👥 <b>Управление сотрудниками</b>\n\nЧто вы хотите сделать?",
        reply_markup=get_employees_management_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "add_employee")
async def add_employee(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return
    
    await state.set_state(AdminStates.waiting_for_employee_name)
    await callback.message.edit_text(
        "👤 <b>Добавление сотрудника</b>\n\nВведите фамилию и имя сотрудника:",
        reply_markup=get_back_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(AdminStates.waiting_for_employee_name, F.text)
async def process_employee_name(message: Message, state: FSMContext):
    employee_name = message.text.strip()
    await state.update_data(employee_name=employee_name)
    await state.set_state(AdminStates.waiting_for_employee_telegram_id)
    
    await message.answer(
        f"👤 Введите Telegram ID сотрудника (число).\n\n"
        f"Узнать ID можно в боте @idtechwbot",
        reply_markup=get_back_keyboard()
    )

@router.message(AdminStates.waiting_for_employee_telegram_id, F.text)
async def process_employee_telegram_id(message: Message, state: FSMContext):
    try:
        telegram_id = int(message.text.strip())
    except ValueError:
        await message.answer(
            "❌ Пожалуйста, введите число (Telegram ID).",
            reply_markup=get_back_keyboard()
        )
        return
    
    data = await state.get_data()
    employee_name = data['employee_name']
    
    async with async_session() as session:
        user_repo = UserRepository(session)
        
        existing = await user_repo.get_by_telegram_id(telegram_id)
        if existing:
            await message.answer(
                "⚠️ Пользователь с таким ID уже зарегистрирован.",
                reply_markup=get_employees_management_keyboard()
            )
            await state.clear()
            return
        
        await user_repo.create(telegram_id, employee_name, UserRole.employee)
        await message.answer(
            f"✅ Сотрудник \"<b>{employee_name}</b>\" добавлен.",
            reply_markup=get_employees_management_keyboard(),
            parse_mode="HTML"
        )
    
    await state.clear()

@router.callback_query(F.data == "delete_employee")
async def delete_employee(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return
    
    async with async_session() as session:
        user_repo = UserRepository(session)
        employees = await user_repo.get_all_employees()
        
        if not employees:
            await callback.message.edit_text(
                "👥 Сотрудники не добавлены.",
                reply_markup=get_employees_management_keyboard()
            )
            await callback.answer()
            return
        
        await callback.message.edit_text(
            "🗑 <b>Удаление сотрудника</b>\n\nВыберите сотрудника для удаления:",
            reply_markup=get_employees_for_delete_keyboard(employees),
            parse_mode="HTML"
        )
    await callback.answer()

@router.callback_query(F.data.startswith("del_emp:"))
async def confirm_delete_employee(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return
    
    employee_id = int(callback.data.split(":")[1])
    
    async with async_session() as session:
        user_repo = UserRepository(session)
        # Получаем сотрудника по ID
        result = await session.execute(
            "SELECT * FROM users WHERE id = :id",
            {"id": employee_id}
        )
        from database.models import User
        from sqlalchemy import select
        result = await session.execute(
            select(User).where(User.id == employee_id)
        )
        emp = result.scalar_one_or_none()
        
        if not emp:
            await callback.answer("❌ Сотрудник не найден", show_alert=True)
            return
        
        await callback.message.edit_text(
            f"🗑 Удалить сотрудника \"<b>{emp.full_name}</b>\" (ID: {emp.telegram_id})?",
            reply_markup=get_confirm_delete_employee_keyboard(employee_id),
            parse_mode="HTML"
        )
    await callback.answer()

@router.callback_query(F.data.startswith("confirm_del_emp:"))
async def do_delete_employee(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return
    
    employee_id = int(callback.data.split(":")[1])
    
    async with async_session() as session:
        user_repo = UserRepository(session)
        await user_repo.delete(employee_id)
        
        await callback.message.edit_text(
            "✅ Сотрудник удалён.",
            reply_markup=get_employees_management_keyboard()
        )
    await callback.answer()

@router.callback_query(F.data == "list_employees")
async def list_employees(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return
    
    async with async_session() as session:
        user_repo = UserRepository(session)
        employees = await user_repo.get_all_employees()
        
        if not employees:
            text = "👥 Сотрудники не добавлены."
        else:
            employees_list = "\n".join([
                f"• {emp.full_name} - ID: {emp.telegram_id}" 
                for emp in employees
            ])
            text = f"👥 <b>Список сотрудников:</b>\n\n{employees_list}"
        
        await callback.message.edit_text(
            text,
            reply_markup=get_employees_management_keyboard(),
            parse_mode="HTML"
        )
    await callback.answer()
