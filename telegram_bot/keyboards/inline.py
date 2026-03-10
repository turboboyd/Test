from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import List
from database.models import Object, User

def get_employee_main_menu() -> InlineKeyboardMarkup:
    """Главное меню сотрудника"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="📋 Создать отчет", callback_data="create_report"))
    return builder.as_markup()

def get_admin_main_menu() -> InlineKeyboardMarkup:
    """Главное меню администратора"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🏢 Управление объектами", callback_data="manage_objects"))
    builder.row(InlineKeyboardButton(text="👥 Управление сотрудниками", callback_data="manage_employees"))
    return builder.as_markup()

def get_objects_keyboard(objects: List[Object]) -> InlineKeyboardMarkup:
    """Клавиатура выбора объектов"""
    builder = InlineKeyboardBuilder()
    for obj in objects:
        builder.row(InlineKeyboardButton(text=f"🏗 {obj.name}", callback_data=f"select_object:{obj.id}"))
    builder.row(InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main"))
    return builder.as_markup()

def get_back_keyboard() -> InlineKeyboardMarkup:
    """Кнопка назад"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main"))
    return builder.as_markup()

def get_confirm_report_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура подтверждения отчета"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Да, отправить", callback_data="confirm_report"))
    builder.row(InlineKeyboardButton(text="🔄 Заполнить заново", callback_data="restart_report"))
    builder.row(InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main"))
    return builder.as_markup()

def get_report_success_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура после успешного отчета"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="📋 Создать отчет", callback_data="create_report"))
    builder.row(InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main"))
    return builder.as_markup()

# Админские клавиатуры
def get_objects_management_keyboard() -> InlineKeyboardMarkup:
    """Меню управления объектами"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="➕ Добавить объект", callback_data="add_object"))
    builder.row(InlineKeyboardButton(text="🗑 Удалить объект", callback_data="delete_object"))
    builder.row(InlineKeyboardButton(text="📋 Список объектов", callback_data="list_objects"))
    builder.row(InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main"))
    return builder.as_markup()

def get_employees_management_keyboard() -> InlineKeyboardMarkup:
    """Меню управления сотрудниками"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="➕ Добавить сотрудника", callback_data="add_employee"))
    builder.row(InlineKeyboardButton(text="🗑 Удалить сотрудника", callback_data="delete_employee"))
    builder.row(InlineKeyboardButton(text="📋 Список сотрудников", callback_data="list_employees"))
    builder.row(InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main"))
    return builder.as_markup()

def get_objects_for_delete_keyboard(objects: List[Object]) -> InlineKeyboardMarkup:
    """Клавиатура для удаления объектов"""
    builder = InlineKeyboardBuilder()
    for obj in objects:
        builder.row(InlineKeyboardButton(text=f"🏗 {obj.name}", callback_data=f"del_obj:{obj.id}"))
    builder.row(InlineKeyboardButton(text="❌ Отмена", callback_data="manage_objects"))
    return builder.as_markup()

def get_employees_for_delete_keyboard(employees: List[User]) -> InlineKeyboardMarkup:
    """Клавиатура для удаления сотрудников"""
    builder = InlineKeyboardBuilder()
    for emp in employees:
        builder.row(InlineKeyboardButton(
            text=f"👤 {emp.full_name} (ID: {emp.telegram_id})", 
            callback_data=f"del_emp:{emp.id}"
        ))
    builder.row(InlineKeyboardButton(text="❌ Отмена", callback_data="manage_employees"))
    return builder.as_markup()

def get_confirm_delete_object_keyboard(object_id: int) -> InlineKeyboardMarkup:
    """Подтверждение удаления объекта"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"confirm_del_obj:{object_id}"))
    builder.row(InlineKeyboardButton(text="❌ Нет", callback_data="manage_objects"))
    return builder.as_markup()

def get_confirm_delete_employee_keyboard(employee_id: int) -> InlineKeyboardMarkup:
    """Подтверждение удаления сотрудника"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"confirm_del_emp:{employee_id}"))
    builder.row(InlineKeyboardButton(text="❌ Нет", callback_data="manage_employees"))
    return builder.as_markup()

# Клавиатуры для еженедельного опроса
def get_survey_start_keyboard() -> InlineKeyboardMarkup:
    """Начало опроса"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Да, ответить", callback_data="start_survey"))
    return builder.as_markup()

def get_survey_confirm_keyboard() -> InlineKeyboardMarkup:
    """Подтверждение ответов опроса"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Отправить", callback_data="submit_survey"))
    builder.row(InlineKeyboardButton(text="🔄 Заполнить заново", callback_data="restart_survey"))
    return builder.as_markup()

def get_done_photos_keyboard() -> InlineKeyboardMarkup:
    """Кнопка завершения загрузки фото"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Готово, продолжить", callback_data="photos_done"))
    builder.row(InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main"))
    return builder.as_markup()
