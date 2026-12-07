import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.models.base import (
    Base,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)

if TYPE_CHECKING:
    from backend.app.models.analysis_run import AnalysisRun
    from backend.app.models.cleaning_run import CleaningRun
    from backend.app.models.user_profile import UserProfile


class Dataset(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A dataset uploaded and owned by one DataInsight user."""

    __tablename__ = "datasets"

    __table_args__ = (
        UniqueConstraint("id", "owner_id", name="uq_datasets_id_owner"),
        CheckConstraint(
            "file_size_bytes >= 0",
            name="file_size_nonnegative",
        ),
        CheckConstraint(
            "row_count IS NULL OR row_count >= 0",
            name="row_count_nonnegative",
        ),
        CheckConstraint(
            "column_count IS NULL OR column_count >= 0",
            name="column_count_nonnegative",
        ),
        Index("ix_datasets_owner_created", "owner_id", "created_at"),
    )

    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    storage_path: Mapped[str] = mapped_column(
        String(500),
        unique=True,
        nullable=False,
    )

    file_format: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    file_size_bytes: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    row_count: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    column_count: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="uploaded",
        nullable=False,
    )

    dataset_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )

    owner: Mapped["UserProfile"] = relationship(
        back_populates="datasets",
    )

    analysis_runs: Mapped[list["AnalysisRun"]] = relationship(
        back_populates="dataset",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    cleaning_runs: Mapped[list["CleaningRun"]] = relationship(
        back_populates="dataset",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
