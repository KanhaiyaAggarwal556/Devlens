from sqlalchemy import String, Integer, DateTime
from sqlalchemy import func
from datetime import datetime
from sqlalchemy.orm import Mapped, mapped_column
from app.database.connection import Base


class Repository(Base):
    __tablename__ = "repositories"

    id: Mapped[int] = mapped_column(Integer, primary_key = True, autoincrement = True)
    repo_url: Mapped[str] = mapped_column(String(255), nullable = False, unique = True)
    owner: Mapped[str] = mapped_column(String(255), nullable = False)
    name: Mapped[str] = mapped_column(String(255), nullable = False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),nullable =False, server_default=func.now())
                                                 