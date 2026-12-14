from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class ActivityItem(BaseModel):
    id: UUID
    activity_type: Literal["analysis", "cleaning", "report"]
    dataset_name: str
    status: str
    description: str
    created_at: datetime


class ActivitySummary(BaseModel):
    analyses_completed: int
    cleaning_operations: int
    reports_generated: int
    recent_activity: list[ActivityItem]
