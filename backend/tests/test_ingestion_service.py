import pytest

from pydantic import ValidationError
from app.services.ingestion_service import fetch_repository_tree
from app.schemas.github_schema import GitHubRepositoryTree
from app.clients.github_exceptions import (
    GitHubAPIError,
    GitHubRateLimitError
)


@pytest.mark.parametrize(
    "truncated, entries",
    [
        (
            False,
            [
                {
                    "path": "src",
                    "type": "tree",
                    "mode": "040000",
                    "sha": "directory-sha"
                },
                {
                    "path": "src/main.py",
                    "type": "blob",
                    "mode": "040000",
                    "sha": "file-sha",
                    "size": 2400
                }
            ]
        ),
        (
            True,
            [
                {
                    "path": "src/main.py",
                    "type": "blob",
                    "mode": "040000",
                    "sha": "file-sha",
                    "size": 2400
                }
            ]
        ),
        (False, [])
    ]
)
def test_fetch_repository_tree_success(
    mock_github, truncated, entries
):
    tree_data = {
        "sha": "root-tree-sha",
        "tree": entries,
        "truncated": truncated
    }
    mock_github.fetch_repository_tree.return_value = tree_data
    result = fetch_repository_tree("react", "react", "main", mock_github)
    assert isinstance(result, GitHubRepositoryTree)
    assert result.model_dump(exclude_unset=True) == tree_data
    mock_github.fetch_repository_tree.assert_called_once_with(
        "react", "react", "main"
    )

def test_fetch_repository_tree_rejects_invalid_response(mock_github):
    mock_github.fetch_repository_tree.return_value = {
        "sha": "root-tree-sha",
        "truncated": False
    }
    with pytest.raises(
        GitHubAPIError,
        match="GitHub returned an invalid repository tree response"
    ) as exc_info:
        fetch_repository_tree("react", "react", "main", mock_github)
    
    mock_github.fetch_repository_tree.assert_called_once_with("react", "react", "main")
    assert isinstance(
        exc_info.value.__cause__,
        ValidationError
    )


def test_fetch_repository_tree_propagates_rate_limit_error(mock_github):

    original_error = GitHubRateLimitError(
        "GitHub API rate limit exceeded"
    )
    mock_github.fetch_repository_tree.side_effect = original_error
    with pytest.raises(
        GitHubRateLimitError,
        match="GitHub API rate limit exceeded"
    ) as exc_info:
        fetch_repository_tree("react", "react", "main", mock_github)
    
    mock_github.fetch_repository_tree.assert_called_once_with("react", "react", "main")
    assert exc_info.value is original_error