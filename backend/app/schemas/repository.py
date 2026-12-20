from pydantic import BaseModel, ConfigDict
from datetime import datetime


class RepositoryRequest(BaseModel):
    repo_url: str


class RepositoryResponse(BaseModel):
    id: int
    repo_url: str
    owner: str
    name: str
    github_id: int
    description: str | None
    default_branch: str
    primary_language: str | None
    size_kb: int
    github_pushed_at: datetime | None
    metadata_fetched_at: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)