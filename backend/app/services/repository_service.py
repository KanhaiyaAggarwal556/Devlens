from urllib.parse import urlparse
from app.services.validate_repository_service import validate_repository_url
from app.database.models import Repository
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.utils.url_utils import normalize_repository_url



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

def save_repository(repo_url:str, db:Session)->tuple[Repository, bool]:
    processed = process_repository(repo_url)
    existing_repository = get_repository_by_url(processed["repo_url"], db)
    if existing_repository is not None:
        return (existing_repository, False)
    repository = Repository(
        repo_url=processed["repo_url"],
        owner=processed["owner"],
        name=processed["repository"]
    )
    try:
        db.add(repository)
        db.commit()
    except IntegrityError:
        db.rollback()
        existing_repository = get_repository_by_url(processed["repo_url"], db)
        if existing_repository is not None:
            return (existing_repository, False)
        raise
    except SQLAlchemyError:
        db.rollback()
        raise
    db.refresh(repository)
    return (repository, True)

def get_repository_by_url(repo_url:str, db:Session):
    statement = select(Repository).where(
        Repository.repo_url == repo_url
    )
    result = db.execute(statement)
    existing_repository = result.scalar_one_or_none()
    return existing_repository