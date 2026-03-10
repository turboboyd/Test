from sqlalchemy import Column, Integer, BigInteger, String, Date, DateTime, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.orm import relationship
from database.connection import Base
import enum
from datetime import datetime

class UserRole(enum.Enum):
    employee = "employee"
    admin = "admin"

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), default=UserRole.employee, nullable=False)
    
    daily_reports = relationship("DailyReport", back_populates="user")

class Object(Base):
    __tablename__ = "objects"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), unique=True, nullable=False)
    
    daily_reports = relationship("DailyReport", back_populates="object")

class DailyReport(Base):
    __tablename__ = "daily_reports"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    object_id = Column(Integer, ForeignKey("objects.id"), nullable=False)
    report_date = Column(Date, nullable=False, index=True)
    drive_folder_id = Column(String(255), nullable=True)
    sheet_file_id = Column(String(255), nullable=True)
    sheet_row_number = Column(Integer, nullable=True)
    first_report_at = Column(DateTime, default=datetime.utcnow)
    last_report_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    description_cache = Column(Text, nullable=True)
    
    user = relationship("User", back_populates="daily_reports")
    object = relationship("Object", back_populates="daily_reports")

class WeeklySurveyResponse(Base):
    __tablename__ = "weekly_survey_responses"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    survey_date = Column(Date, nullable=False)
    question1_answer = Column(Text, nullable=True)
    question2_answer = Column(Text, nullable=True)
    question3_answer = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User")
