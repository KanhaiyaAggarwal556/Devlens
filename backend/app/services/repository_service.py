from urllib.parse import urlparse
from pydantic import ValidationError
from app.services.validate_repository_service import validate_repository_url
from app.database.models import Repository
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.utils.url_utils import normalize_repository_url
from app.clients.github_client import GitHubClient
from app.schemas.github_schema import GitHubRepositoryMetadata
from datetime import datetime, timezone
from app.clients.github_exceptions import GitHubAPIError


def process_repository(repo_url: str):
    if(not validate_repository_url(repo_url)):
        raise ValueError("Invalid repository URL")

    normalized_url = normalize_repository_url(repo_url)
    parsed = urlparse(normalized_url)
    segments = [s for s in parsed.path.strip("/").split("/") if s]
    owner_name = segments[0]
    repository_name = segments[1]
    return {
        "repo_url": normalized_url,
        "owner": owner_name,
        "repository": repository_name
    }

def save_repository(repo_url:str, db:Session, github: GitHubClient)->tuple[Repository, bool]:
    processed = process_repository(repo_url)
    metadata = None
    canonical_url = None
    try:
        existing_repository = get_repository_by_url(processed["repo_url"], db)
        if (existing_repository is not None 
            and existing_repository.github_id is not None
            and existing_repository.metadata_fetched_at is not None):
            return (existing_repository, False)
        metadata = fetch_repository_metadata(
            processed["owner"],
            processed["repository"],
            github
        )
        if metadata.is_private: 
            raise ValueError("Private repository can not be processed")
        canonical_url = process_repository(metadata.repo_url)["repo_url"]
        repository_by_id = get_repository_by_github_id(metadata.github_id, db)
        repository_by_canonical_url = get_repository_by_url(canonical_url, db)
        candidates = {}
        repositories = [
            existing_repository,
            repository_by_id,
            repository_by_canonical_url
        ]
        for repository in repositories:
            if repository is not None:
                candidates[repository.id] = repository
        if len(candidates)>1:
            raise ValueError("Conflicting repository records found")
        if len(candidates) == 0:
            repository = Repository(
                repo_url= canonical_url,
                owner= metadata.owner,
                name= metadata.name
            )
            is_new = True
        else:
            repository = next(iter(candidates.values()))
            is_new = False
        if (repository.github_id is not None 
            and metadata.github_id != repository.github_id):
            raise ValueError("Repository identity mismatch")

        update_repository_metadata(repository, metadata)
        if(is_new):
            db.add(repository)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if (getattr(error.orig, "sqlstate", None) != "23505"
            or metadata is None 
            or canonical_url is None
        ):
            raise

        existing_repository = get_repository_by_github_id(metadata.github_id, db)
        if (existing_repository is not None
            and existing_repository.repo_url == canonical_url
            and existing_repository.metadata_fetched_at is not None
            ):
            return (existing_repository, False)
        raise
    except Exception:
        db.rollback()
        raise
    db.refresh(repository)
    return (repository, is_new)

def get_repository_by_url(repo_url:str, db:Session):
    statement = select(Repository).where(
        Repository.repo_url == repo_url
    )
    result = db.execute(statement)
    existing_repository = result.scalar_one_or_none()
    return existing_repository


def fetch_repository_metadata(
    owner: str,
    repository: str,
    github: GitHubClient
) -> GitHubRepositoryMetadata:

    data = github.fetch_repository_metadata(
        owner, repository
    )
    try:
        metadata = GitHubRepositoryMetadata.model_validate(data)
    except ValidationError as error :
        raise GitHubAPIError("GitHub returned an invalid repository metadata response") from error
    return metadata


def get_repository_by_github_id(github_id: int, db:Session)->Repository|None:
    statement = select(Repository).where(
        Repository.github_id == github_id
    )
    result = db.execute(statement)
    existing_repository = result.scalar_one_or_none()
    return existing_repository

def update_repository_metadata(
    repository: Repository,
    metadata: GitHubRepositoryMetadata
) -> None:

    metadata_values = metadata.model_dump()

    metadata_values["repo_url"] = normalize_repository_url(
        metadata.repo_url
    )

    for field, value in metadata_values.items():
        setattr(repository, field, value)

    repository.metadata_fetched_at = datetime.now(
        timezone.utc
    )