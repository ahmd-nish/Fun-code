# Import every model here so Alembic can discover them all in one place.
from src.models.user import User, UserRole
from src.models.problem import Problem, Difficulty
from src.models.session import Session, SessionStatus
from src.models.event import Event
from src.models.run import Run
from src.models.report import Report, ReportStatus

__all__ = [
    "User", "UserRole",
    "Problem", "Difficulty",
    "Session", "SessionStatus",
    "Event",
    "Run",
    "Report", "ReportStatus",
]
