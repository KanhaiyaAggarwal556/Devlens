from  unittest.mock import MagicMock
from sqlalchemy.orm import Session
from app.database.models import Repository
from app.services.repository_service import save_repository
import pytest
from datetime import datetime, timezone
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from pydantic import ValidationError
from app.clients.github_exceptions import GitHubAPIError



def test_save_repository_returns_existing_repository(mock_github):
    repo_url = "https://github.com/facebook/react"
    mock_db = MagicMock(spec=Session)

    expected = Repository(
        id=1,
        repo_url=repo_url,
        owner="facebook",
        name="react",
        github_id=10270250,
        metadata_fetched_at=datetime.now(timezone.utc)
    )
    mock_db.execute.return_value.scalar_one_or_none.return_value = expected
    output = save_repository(repo_url, mock_db, mock_github)
    assert output[0] == expected
    assert output[1] == False
    mock_db.execute.assert_called_once()
    mock_github.fetch_repository_metadata.assert_not_called()
    mock_db.commit.assert_not_called()
    mock_db.refresh.assert_not_called()
    mock_db.rollback.assert_not_called()


def test_save_repository_creates_new_repository(mock_github):
    # Arrange
    repo_url = "https://github.com/facebook/react"
    mock_db = MagicMock(spec=Session)
    # Configure the mock here
    mock_db.execute.return_value.scalar_one_or_none.return_value = None
    # Act
    repository, created = save_repository(repo_url, mock_db, mock_github)

    assert repository.repo_url == "https://github.com/react/react"
    assert repository.owner == "react"
    assert repository.name == "react"
    assert repository.github_id == 10270250
    assert repository.metadata_fetched_at is not None
    assert created is True
    assert mock_db.execute.call_count == 3
    mock_github.fetch_repository_metadata.assert_called_once_with(
        "facebook", "react"
    )
    mock_db.add.assert_called_once_with(repository)
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_called_once_with(repository)
    mock_db.rollback.assert_not_called()

def test_save_repository_rejects_invalid_url(mock_github):
    repo_url = "https://google.com"
    mock_db = MagicMock(spec = Session)

    with pytest.raises(ValueError, match = "Invalid repository URL"):
        save_repository(repo_url, mock_db, mock_github)
    mock_github.fetch_repository_metadata.assert_not_called()
    mock_db.execute.assert_not_called()
    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_called()
    mock_db.refresh.assert_not_called()
    mock_db.rollback.assert_not_called()

def test_save_repository_uses_normalized_url(mock_github):
    repo_url = "https://github.com/Facebook/React.git/"
    mock_db = MagicMock(spec = Session)
    normalised_url = "https://github.com/facebook/react"
    expected = Repository(
        id=1,
        repo_url=normalised_url,
        owner="facebook",
        name="react",
        github_id=10270250,
        metadata_fetched_at=datetime.now(timezone.utc)
    )
    mock_db.execute.return_value.scalar_one_or_none.return_value = expected
    repository, created = save_repository(repo_url, mock_db, mock_github)
    mock_github.fetch_repository_metadata.assert_not_called()
    assert repository is expected
    assert repository.repo_url == normalised_url
    assert created is False

    mock_db.execute.assert_called_once()
    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_called()
    mock_db.refresh.assert_not_called()
    mock_db.rollback.assert_not_called()

    statement = mock_db.execute.call_args.args[0]
    assert normalised_url in statement.compile().params.values()


def test_save_repository_handles_integrity_error(mock_github):
    repo_url = "https://github.com/Facebook/React.git/"
    mock_db = MagicMock(spec = Session)
    normalised_url = "https://github.com/react/react"
    expected = Repository(
        id=1,
        repo_url=normalised_url,
        owner="react",
        name="react",
        github_id=10270250,
        metadata_fetched_at=datetime.now(timezone.utc)
    )
    original_error = Exception("Duplicate repository")
    original_error.sqlstate = "23505"
    mock_db.execute.return_value.scalar_one_or_none.side_effect = [None, None, None, expected]
    mock_db.commit.side_effect = IntegrityError(
        statement = None,
        params= None,
        orig = original_error
    )

    repository, created = save_repository(repo_url, mock_db, mock_github)

    assert repository is expected
    assert created is False

    assert mock_db.execute.call_count == 4
    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_not_called()
    mock_db.rollback.assert_called_once()

def test_save_repository_reraises_integrity_error(mock_github):
    repo_url = "https://github.com/Facebook/React.git/"
    original_error = Exception("Duplicate repository")
    original_error.sqlstate = "23505"
    mock_db = MagicMock(spec = Session)
    mock_db.execute.return_value.scalar_one_or_none.side_effect = [None, None, None, None]
    mock_db.commit.side_effect = IntegrityError(
        statement = None,
        params= None,
        orig = original_error
    )

    with pytest.raises(IntegrityError, match = "Duplicate repository"):
        save_repository(repo_url, mock_db, mock_github)

    assert mock_db.execute.call_count == 4
    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_not_called()
    mock_db.rollback.assert_called_once()

def test_save_repository_handles_sqlalchemy_error(mock_github):
    repo_url = "https://github.com/Facebook/React.git/"
    mock_db = MagicMock(spec = Session)
    mock_db.execute.return_value.scalar_one_or_none.return_value = None
    mock_db.commit.side_effect = SQLAlchemyError("Database failure")
    with pytest.raises(SQLAlchemyError, match = "Database failure"):
        save_repository( repo_url, mock_db, mock_github)

    assert mock_db.execute.call_count == 3
    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_not_called()
    mock_db.rollback.assert_called_once()

def test_save_repository_rejects_invalid_metadata(mock_github):
    repo_url = "https://github.com/Facebook/React.git/"
    mock_db = MagicMock(spec = Session)
    mock_db.execute.return_value.scalar_one_or_none.return_value = None
    mock_github.fetch_repository_metadata.return_value = {
        "id": 10270250
    }
    with pytest.raises(
        GitHubAPIError,
        match="GitHub returned an invalid repository metadata response"
    ) as exc_info:
        save_repository(repo_url, mock_db, mock_github)
    assert isinstance(
        exc_info.value.__cause__,
        ValidationError
    )
    mock_db.execute.assert_called_once()
    mock_github.fetch_repository_metadata.assert_called_once_with("facebook", "react")
    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_called()
    mock_db.refresh.assert_not_called()
    mock_db.rollback.assert_called_once()