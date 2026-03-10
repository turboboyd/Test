from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, and_
from sqlalchemy.orm import selectinload
from database.models import User, Object, DailyReport, WeeklySurveyResponse, UserRole
from datetime import date, datetime
from typing import Optional, List

class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def get_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        result = await self.session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()
    
    async def get_all_employees(self) -> List[User]:
        result = await self.session.execute(
            select(User).where(User.role == UserRole.employee)
        )
        return result.scalars().all()
    
    async def get_all_admins(self) -> List[User]:
        result = await self.session.execute(
            select(User).where(User.role == UserRole.admin)
        )
        return result.scalars().all()
    
    async def get_all_users(self) -> List[User]:
        result = await self.session.execute(select(User))
        return result.scalars().all()
    
    async def create(self, telegram_id: int, full_name: str, role: UserRole = UserRole.employee) -> User:
        user = User(telegram_id=telegram_id, full_name=full_name, role=role)
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user
    
    async def delete(self, user_id: int) -> bool:
        result = await self.session.execute(
            delete(User).where(User.id == user_id)
        )
        await self.session.commit()
        return result.rowcount > 0

class ObjectRepository:
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def get_by_name(self, name: str) -> Optional[Object]:
        result = await self.session.execute(
            select(Object).where(Object.name == name)
        )
        return result.scalar_one_or_none()
    
    async def get_by_id(self, object_id: int) -> Optional[Object]:
        result = await self.session.execute(
            select(Object).where(Object.id == object_id)
        )
        return result.scalar_one_or_none()
    
    async def get_all(self) -> List[Object]:
        result = await self.session.execute(select(Object))
        return result.scalars().all()
    
    async def create(self, name: str) -> Object:
        obj = Object(name=name)
        self.session.add(obj)
        await self.session.commit()
        await self.session.refresh(obj)
        return obj
    
    async def delete(self, object_id: int) -> bool:
        result = await self.session.execute(
            delete(Object).where(Object.id == object_id)
        )
        await self.session.commit()
        return result.rowcount > 0

class DailyReportRepository:
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def get_by_user_object_date(self, user_id: int, object_id: int, report_date: date) -> Optional[DailyReport]:
        result = await self.session.execute(
            select(DailyReport).where(
                and_(
                    DailyReport.user_id == user_id,
                    DailyReport.object_id == object_id,
                    DailyReport.report_date == report_date
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def get_users_with_reports_today(self, report_date: date) -> List[int]:
        result = await self.session.execute(
            select(DailyReport.user_id).where(DailyReport.report_date == report_date).distinct()
        )
        return [row[0] for row in result.fetchall()]
    
    async def get_reports_for_date(self, report_date: date) -> List[DailyReport]:
        result = await self.session.execute(
            select(DailyReport)
            .options(selectinload(DailyReport.user), selectinload(DailyReport.object))
            .where(DailyReport.report_date == report_date)
        )
        return result.scalars().all()
    
    async def create(self, user_id: int, object_id: int, report_date: date, 
                     drive_folder_id: str, sheet_file_id: str, sheet_row_number: int,
                     description: str) -> DailyReport:
        report = DailyReport(
            user_id=user_id,
            object_id=object_id,
            report_date=report_date,
            drive_folder_id=drive_folder_id,
            sheet_file_id=sheet_file_id,
            sheet_row_number=sheet_row_number,
            description_cache=description
        )
        self.session.add(report)
        await self.session.commit()
        await self.session.refresh(report)
        return report
    
    async def update_description(self, report_id: int, new_description: str) -> DailyReport:
        result = await self.session.execute(
            select(DailyReport).where(DailyReport.id == report_id)
        )
        report = result.scalar_one_or_none()
        if report:
            report.description_cache = new_description
            report.last_report_at = datetime.utcnow()
            await self.session.commit()
            await self.session.refresh(report)
        return report

class WeeklySurveyRepository:
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create(self, user_id: int, survey_date: date, q1: str, q2: str, q3: str) -> WeeklySurveyResponse:
        response = WeeklySurveyResponse(
            user_id=user_id,
            survey_date=survey_date,
            question1_answer=q1,
            question2_answer=q2,
            question3_answer=q3
        )
        self.session.add(response)
        await self.session.commit()
        await self.session.refresh(response)
        return response
