from sqlalchemy import select, func
import pytest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.database.models import Repository
from app.services.repository_service import save_repository


def test_repository_persistence(db_session, mock_github):
    repo_url = "https://github.com/Facebook/React.git/"

    repository, created = save_repository(
        repo_url, db_session, mock_github
    )

    assert created is True
    assert repository.id is not None

    db_session.expunge_all()

    statement = select(Repository).where(
        Repository.repo_url == "https://github.com/react/react"
    )

    saved_repository = db_session.execute(
        statement
    ).scalar_one()

    assert saved_repository.owner == "react"
    assert saved_repository.name == "react"
    assert saved_repository.repo_url == "https://github.com/react/react"
    assert saved_repository.github_id == 10270250
    assert saved_repository.default_branch == "main"
    assert saved_repository.primary_language == "JavaScript"
    assert saved_repository.size_kb == 120000
    assert saved_repository.metadata_fetched_at is not None

def test_duplicate_repository_prevention(db_session, mock_github):
    repo_url1 = "https://github.com/Facebook/React.git/"
    repo_url2 = "https://github.com/Facebook/React"
    
    repository1, created1 = save_repository(
        repo_url1, db_session, mock_github
    )
    repository2, created2 = save_repository(
        repo_url2, db_session, mock_github
    )

    assert created1 is True
    assert created2 is False
    assert repository1.id == repository2.id

    statement = select(func.count()).select_from(Repository)
    count = db_session.execute(statement).scalar_one()
    assert repository1.github_id == repository2.github_id == 10270250
    assert count == 1

def test_repository_unique_constraint(db_session):
    repo_url = "https://github.com/facebook/react"

    first = Repository(
        repo_url=repo_url,
        owner="facebook",
        name="react"
    )

    second = Repository(
        repo_url=repo_url,
        owner="facebook",
        name="react"
    )

    db_session.add(first)
    db_session.commit()

    db_session.add(second)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()

def test_concurrent_repository_creation(db_session, test_engine, mock_github):
    repo_url = "https://github.com/facebook/react"

    barrier = Barrier(2)

    def worker():
        with Session(bind=test_engine) as db:
            original_commit = db.commit

            def synchronized_commit():
                barrier.wait(timeout=10)
                original_commit()

            db.commit = synchronized_commit

            repository, created = save_repository(repo_url, db, mock_github)

            return repository.id, created

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(worker)
        second = executor.submit(worker)

        first_id, first_created = first.result(timeout=20)
        second_id, second_created = second.result(timeout=20)

    assert first_id == second_id

    assert sorted([first_created, second_created]) == [False, True]

    statement = select(func.count()).select_from(Repository)
    count = db_session.execute(statement).scalar_one()

    assert count == 1

def test_legacy_repository_enrichment(db_session, mock_github):
    repo_url = "https://github.com/facebook/react"
    
    repo = Repository(
        repo_url=repo_url,
        owner="facebook",
        name="react"
    )
    db_session.add(repo)
    db_session.commit()
    original_id = repo.id
    repository, created = save_repository(
        repo_url, db_session, mock_github
    )

    assert created is False
    assert original_id == repository.id
    assert repository.repo_url == "https://github.com/react/react"
    assert repository.owner == "react"
    assert repository.github_id == 10270250
    assert repository.default_branch == "main"
    assert repository.primary_language == "JavaScript"
    assert repository.size_kb == 120000
    assert repository.metadata_fetched_at is not None
    statement = select(func.count()).select_from(Repository)
    count = db_session.execute(statement).scalar_one()
    assert count == 1
    mock_github.fetch_repository_metadata.assert_called_once_with(
        "facebook", "react"
    )

def test_canonical_identity_deduplication(db_session, mock_github):
    repo_url1 = "https://github.com/react/react"
    repo_url2 = "https://github.com/facebook/react"

    repository1, created1 = save_repository(
        repo_url1, db_session, mock_github
    )
    repository2, created2 = save_repository(
        repo_url2, db_session, mock_github
    )

    assert created1 is True
    assert created2 is False
    assert repository1.id == repository2.id
    assert repository1.github_id == repository2.github_id == 10270250
    assert repository1.repo_url == "https://github.com/react/react"
    assert repository2.repo_url == "https://github.com/react/react"
    statement = select(func.count()).select_from(Repository)
    count = db_session.execute(statement).scalar_one()
    assert count == 1
    assert mock_github.fetch_repository_metadata.call_count == 2