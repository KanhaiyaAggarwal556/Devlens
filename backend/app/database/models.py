from sqlalchemy import (
    String,
    Integer,
    BigInteger,
    DateTime,
    Text,
    Boolean,
    func
)
from sqlalchemy import UniqueConstraint
from datetime import datetime
from sqlalchemy.orm import Mapped, mapped_column
from app.database.connection import Base


class Repository(Base):
    __tablename__ = "repositories"

    __table_args__ = (
        UniqueConstraint(
            "github_id",
            name="uq_repositories_github_id"
        ),
    )

    # Internal identity
    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    repo_url: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True
    )

    owner: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    # GitHub identity
    github_id: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True
    )

    # Repository metadata
    description: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    default_branch: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    primary_language: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    size_kb: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True
    )

    stars_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    forks_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    is_archived: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )

    is_private: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )

    # GitHub timestamps
    github_created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    github_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    github_pushed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # DevLens timestamps
    metadata_fetched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )