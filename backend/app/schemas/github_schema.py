from datetime import datetime

from pydantic import BaseModel, Field, AliasPath
from typing import Literal, List


class GitHubRepositoryMetadata(BaseModel):

    github_id: int = Field(alias="id")

    owner: str = Field(
        validation_alias=AliasPath("owner", "login")
    )

    name: str

    repo_url: str = Field(alias="html_url")

    description: str | None

    default_branch: str

    primary_language: str | None = Field(
        alias="language"
    )

    size_kb: int = Field(alias="size", ge=0)

    stars_count: int = Field(
        alias="stargazers_count", ge=0
    )

    forks_count: int = Field(ge=0)

    is_archived: bool = Field(alias="archived")

    is_private: bool = Field(alias="private")

    github_created_at: datetime = Field(
        alias="created_at"
    )

    github_updated_at: datetime = Field(
        alias="updated_at"
    )

    github_pushed_at: datetime | None = Field(
        alias="pushed_at"
    )

class GitHubTreeEntry(BaseModel):
    path: str
    type: Literal["tree", "blob", "commit"]
    mode: str
    sha: str
    size: int | None = Field(default=None, ge=0)

class GitHubRepositoryTree(BaseModel):
    sha: str
    tree: List[GitHubTreeEntry]
    truncated: bool

class GitHubBlobResponse(BaseModel):
    sha:str
    size: int = Field(ge = 0)
    encoding: str
    content: str
