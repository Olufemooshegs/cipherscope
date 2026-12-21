"""Import all models here so Alembic can discover them."""
from app.models.assessment import Assessment
from app.models.benchmark import BenchmarkRun
from app.models.finding import Finding
from app.models.project import Project
from app.models.report import Report
from app.models.scan import Scan
from app.models.user import User

__all__ = [
    "Assessment",
    "BenchmarkRun",
    "Finding",
    "Project",
    "Report",
    "Scan",
    "User",
]