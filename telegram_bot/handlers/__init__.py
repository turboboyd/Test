from handlers.employee import router as employee_router
from handlers.admin import router as admin_router
from handlers.survey import router as survey_router, send_weekly_survey
from handlers.stats import router as stats_router

__all__ = [
    "employee_router",
    "admin_router",
    "survey_router",
    "stats_router",
    "send_weekly_survey"
]
