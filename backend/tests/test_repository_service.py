from  unittest.mock import MagicMock
from sqlalchemy.orm import Session
from app.database.models import Repository
from app.services.repository_service import save_repository
import pytest
from sqlalchemy.exc import IntegrityError, SQLAlchemyError



def test_save_repository_returns_existing_repository():
    repo_url = "https://github.com/facebook/react"
    mock_db = MagicMock(spec=Session)

    expected = Repository(
        id=1,
        repo_url=repo_url,
        owner="facebook",
        name="react"
    )
    mock_db.execute.return_value.scalar_one_or_none.return_value = expected
    output = save_repository(repo_url, mock_db)
    assert output[0] == expected
    assert output[1] == False
    mock_db.execute.assert_called_once()
    mock_db.commit.assert_not_called()
    mock_db.refresh.assert_not_called()
    mock_db.rollback.assert_not_called()


def test_save_repository_creates_new_repository():
    # Arrange
    repo_url = "https://github.com/facebook/react"
    mock_db = MagicMock(spec=Session)
    # Configure the mock here
    mock_db.execute.return_value.scalar_one_or_none.return_value = None
    # Act
    repository, created = save_repository(repo_url, mock_db)

    assert repository.repo_url == repo_url
    assert repository.owner == "facebook"
    assert repository.name == "react"
    assert created is True
    mock_db.execute.assert_called_once()
    mock_db.add.assert_called_once_with(repository)
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_called_once_with(repository)
    mock_db.rollback.assert_not_called()

def test_save_repository_rejects_invalid_url():
    repo_url = "https://google.com"
    mock_db = MagicMock(spec = Session)

    with pytest.raises(ValueError, match = "Invalid repository URL"):
        save_repository(repo_url, mock_db)

    mock_db.execute.assert_not_called()
    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_called()
    mock_db.refresh.assert_not_called()
    mock_db.rollback.assert_not_called()

def test_save_repository_uses_normalized_url():
    repo_url = "https://github.com/Facebook/React.git/"
    mock_db = MagicMock(spec = Session)
    normalised_url = "https://github.com/facebook/react"
    expected = Repository(
        id=1,
        repo_url=normalised_url,
        owner="facebook",
        name="react"
    )
    mock_db.execute.return_value.scalar_one_or_none.return_value = expected
    repository, created = save_repository(repo_url, mock_db)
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


def test_save_repository_handles_integrity_error():
    repo_url = "https://github.com/Facebook/React.git/"
    mock_db = MagicMock(spec = Session)
    normalised_url = "https://github.com/facebook/react"
    expected = Repository(
        id=1,
        repo_url=normalised_url,
        owner="facebook",
        name="react"
    )
    mock_db.execute.return_value.scalar_one_or_none.side_effect = [None, expected]
    mock_db.commit.side_effect = IntegrityError(
        statement = None,
        params= None,
        orig = Exception("Duplicate repository")
    )

    repository, created = save_repository(repo_url, mock_db)

    assert repository is expected
    assert created is False

    assert mock_db.execute.call_count == 2
    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_not_called()
    mock_db.rollback.assert_called_once()

def test_save_repository_reraises_integrity_error():
    repo_url = "https://github.com/Facebook/React.git/"
    mock_db = MagicMock(spec = Session)
    mock_db.execute.return_value.scalar_one_or_none.side_effect = [None, None]
    mock_db.commit.side_effect = IntegrityError(
        statement = None,
        params= None,
        orig = Exception("Duplicate repository")
    )

    with pytest.raises(IntegrityError, match = "Duplicate repository"):
        save_repository(repo_url, mock_db)

    assert mock_db.execute.call_count == 2
    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_not_called()
    mock_db.rollback.assert_called_once()

def test_save_repository_handles_sqlalchemy_error():
    repo_url = "https://github.com/Facebook/React.git/"
    mock_db = MagicMock(spec = Session)
    mock_db.execute.return_value.scalar_one_or_none.return_value = None
    mock_db.commit.side_effect = SQLAlchemyError("Database failure")
    with pytest.raises(SQLAlchemyError, match = "Database failure"):
        save_repository( repo_url, mock_db)

    mock_db.execute.assert_called_once()
    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_not_called()
    mock_db.rollback.assert_called_once()

