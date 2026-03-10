from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import async_session, UserRepository, WeeklySurveyRepository
from keyboards import get_survey_start_keyboard, get_survey_confirm_keyboard
from datetime import date

router = Router()

class SurveyStates(StatesGroup):
    waiting_for_q1 = State()
    waiting_for_q2 = State()
    waiting_for_q3 = State()
    waiting_for_confirmation = State()

SURVEY_INTRO = """📝 <b>Еженедельный опрос</b>

Ответьте, пожалуйста, на несколько вопросов о прошедшей рабочей неделе. 
Это поможет нам улучшить условия труда. Начнём?"""

QUESTION_1 = "1️⃣ Что не понравилось на этой неделе?"
QUESTION_2 = "2️⃣ Что помешало эффективному выполнению твоей работы? (инструменты, материалы, сломанный лифт и т.п.)"
QUESTION_3 = "3️⃣ Что можно улучшить? (Ваши предложения)"

@router.callback_query(F.data == "start_survey")
async def start_survey(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SurveyStates.waiting_for_q1)
    await callback.message.edit_text(
        QUESTION_1,
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(SurveyStates.waiting_for_q1, F.text)
async def process_q1(message: Message, state: FSMContext):
    await state.update_data(q1=message.text)
    await state.set_state(SurveyStates.waiting_for_q2)
    await message.answer(QUESTION_2, parse_mode="HTML")

@router.message(SurveyStates.waiting_for_q2, F.text)
async def process_q2(message: Message, state: FSMContext):
    await state.update_data(q2=message.text)
    await state.set_state(SurveyStates.waiting_for_q3)
    await message.answer(QUESTION_3, parse_mode="HTML")

@router.message(SurveyStates.waiting_for_q3, F.text)
async def process_q3(message: Message, state: FSMContext):
    await state.update_data(q3=message.text)
    await state.set_state(SurveyStates.waiting_for_confirmation)
    
    data = await state.get_data()
    
    await message.answer(
        f"📋 <b>Проверьте ваши ответы:</b>\n\n"
        f"1️⃣ {data['q1']}\n\n"
        f"2️⃣ {data['q2']}\n\n"
        f"3️⃣ {data['q3']}\n\n"
        f"Всё верно?",
        reply_markup=get_survey_confirm_keyboard(),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "submit_survey", SurveyStates.waiting_for_confirmation)
async def submit_survey(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    
    async with async_session() as session:
        user_repo = UserRepository(session)
        survey_repo = WeeklySurveyRepository(session)
        
        user = await user_repo.get_by_telegram_id(callback.from_user.id)
        
        if user:
            await survey_repo.create(
                user_id=user.id,
                survey_date=date.today(),
                q1=data['q1'],
                q2=data['q2'],
                q3=data['q3']
            )
    
    await callback.message.edit_text(
        "✅ Ваш отзыв записан. Спасибо за участие!",
        parse_mode="HTML"
    )
    await state.clear()
    await callback.answer()

@router.callback_query(F.data == "restart_survey")
async def restart_survey(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(SurveyStates.waiting_for_q1)
    await callback.message.edit_text(QUESTION_1, parse_mode="HTML")
    await callback.answer()

# Функция для отправки опроса всем сотрудникам (вызывается из scheduler)
async def send_weekly_survey(bot):
    """Отправка еженедельного опроса всем сотрудникам"""
    async with async_session() as session:
        user_repo = UserRepository(session)
        employees = await user_repo.get_all_employees()
        
        for employee in employees:
            try:
                await bot.send_message(
                    employee.telegram_id,
                    SURVEY_INTRO,
                    reply_markup=get_survey_start_keyboard(),
                    parse_mode="HTML"
                )
            except Exception as e:
                print(f"Ошибка отправки опроса сотруднику {employee.full_name}: {e}")
