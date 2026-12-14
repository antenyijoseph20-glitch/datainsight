import logging
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.models import AnalysisRun, CleaningRun, Dataset
from backend.app.schemas.activity import ActivityItem, ActivitySummary
from backend.app.schemas.auth import AuthenticatedUser


logger = logging.getLogger(__name__)


def _save_run(db: Session, run: AnalysisRun | CleaningRun) -> None:
    try:
        db.add(run)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Unable to persist dataset activity")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to save activity history.",
        ) from exc


def record_analysis(
    db: Session,
    dataset: Dataset,
    user: AuthenticatedUser,
    result: dict[str, Any],
) -> None:
    overview = result["overview"]
    _save_run(
        db,
        AnalysisRun(
            dataset_id=dataset.id,
            owner_id=user.id,
            analysis_type="profile",
            status="completed",
            parameters={},
            result_summary={
                "rows": overview["total_rows"],
                "columns": overview["total_columns"],
                "missing_values": overview["missing_values"],
                "duplicate_rows": overview["duplicate_rows"],
            },
            completed_at=datetime.now(timezone.utc),
        ),
    )


def record_cleaning(
    db: Session,
    dataset: Dataset,
    user: AuthenticatedUser,
    config: dict[str, Any],
    original_rows: int,
    cleaned_rows: int,
    actions: list[dict[str, Any]],
) -> None:
    _save_run(
        db,
        CleaningRun(
            dataset_id=dataset.id,
            owner_id=user.id,
            status="completed",
            cleaning_config=config,
            changes_summary={
                "original_rows": original_rows,
                "cleaned_rows": cleaned_rows,
                "actions": actions,
            },
            completed_at=datetime.now(timezone.utc),
        ),
    )


def record_report(
    db: Session,
    dataset: Dataset,
    user: AuthenticatedUser,
    report_format: str,
) -> None:
    _save_run(
        db,
        AnalysisRun(
            dataset_id=dataset.id,
            owner_id=user.id,
            analysis_type="data_quality_report",
            status="completed",
            parameters={"format": report_format},
            result_summary={"filename": dataset.original_filename},
            completed_at=datetime.now(timezone.utc),
        ),
    )


def get_activity_summary(
    db: Session,
    user: AuthenticatedUser,
) -> ActivitySummary:
    try:
        user_analyses = db.query(AnalysisRun).filter(
            AnalysisRun.owner_id == user.id
        )
        analyses_completed = user_analyses.filter(
            AnalysisRun.analysis_type == "profile",
            AnalysisRun.status == "completed",
        ).count()
        reports_generated = user_analyses.filter(
            AnalysisRun.analysis_type == "data_quality_report",
            AnalysisRun.status == "completed",
        ).count()
        cleaning_operations = db.query(CleaningRun).filter(
            CleaningRun.owner_id == user.id,
            CleaningRun.status == "completed",
        ).count()

        analysis_runs = (
            db.query(AnalysisRun, Dataset.name)
            .join(
                Dataset,
                (Dataset.id == AnalysisRun.dataset_id)
                & (Dataset.owner_id == AnalysisRun.owner_id),
            )
            .filter(AnalysisRun.owner_id == user.id)
            .order_by(AnalysisRun.created_at.desc())
            .limit(20)
            .all()
        )
        cleaning_runs = (
            db.query(CleaningRun, Dataset.name)
            .join(
                Dataset,
                (Dataset.id == CleaningRun.dataset_id)
                & (Dataset.owner_id == CleaningRun.owner_id),
            )
            .filter(CleaningRun.owner_id == user.id)
            .order_by(CleaningRun.created_at.desc())
            .limit(20)
            .all()
        )
    except SQLAlchemyError as exc:
        logger.exception("Unable to load dataset activity")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to load activity history.",
        ) from exc

    activity = []

    for run, dataset_name in analysis_runs:
        is_report = run.analysis_type == "data_quality_report"
        report_format = run.parameters.get("format", "").upper()
        activity.append(
            ActivityItem(
                id=run.id,
                activity_type="report" if is_report else "analysis",
                dataset_name=dataset_name,
                status=run.status,
                description=(
                    f"Generated {report_format} quality report."
                    if is_report
                    else "Completed dataset analysis."
                ),
                created_at=run.created_at,
            )
        )

    for run, dataset_name in cleaning_runs:
        activity.append(
            ActivityItem(
                id=run.id,
                activity_type="cleaning",
                dataset_name=dataset_name,
                status=run.status,
                description="Completed a cleaning preview.",
                created_at=run.created_at,
            )
        )

    activity.sort(key=lambda item: item.created_at, reverse=True)

    return ActivitySummary(
        analyses_completed=analyses_completed,
        cleaning_operations=cleaning_operations,
        reports_generated=reports_generated,
        recent_activity=activity[:10],
    )
