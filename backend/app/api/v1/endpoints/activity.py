from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.schemas.activity import ActivitySummary
from backend.app.schemas.auth import AuthenticatedUser
from backend.app.services.activity import get_activity_summary


router = APIRouter(prefix="/activity", tags=["Activity"])


@router.get(
    "",
    response_model=ActivitySummary,
    status_code=status.HTTP_200_OK,
)
def get_activity(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActivitySummary:
    """Return activity counts and recent events for the signed-in user."""

    return get_activity_summary(db, current_user)
