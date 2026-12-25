import pytest

from pydantic import ValidationError
from app.services.ingestion_service import (
    fetch_repository_tree,
    fetch_repository_blob,
    decode_blob_content,
)

from app.schemas.github_schema import (
    GitHubRepositoryTree,
    GitHubBlobResponse,
)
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
                    "mode": "100644",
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
                    "mode": "100644",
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


def test_fetch_repository_blob_success(mock_github):
    blob_data = {
        "sha": "abc123",
        "size": 14,
        "encoding": "base64",
        "content": "cHJpbnQoIkhlbGxvIik=",
        "url": "https://api.github.com/repos/react/react/git/blobs/abc123"
    }
    mock_github.fetch_repository_blob.return_value = blob_data
    result = fetch_repository_blob("react", "react", "abc123", mock_github)
    assert isinstance(result, GitHubBlobResponse)
    assert blob_data["sha"] == result.sha
    assert blob_data["size"] == result.size
    assert blob_data["encoding"] == result.encoding
    assert blob_data["content"] == result.content
    mock_github.fetch_repository_blob.assert_called_once_with(
        "react", "react", "abc123"
    )

def test_fetch_repository_blob_rejects_invalid_response(mock_github):
    blob_data = {
        "sha": "abc123",
        "size": 14,
        "encoding": "base64"
    }
    mock_github.fetch_repository_blob.return_value = blob_data
    with pytest.raises(
        GitHubAPIError,
        match="GitHub returned an invalid repository blob response"
    ) as exc_info:
        fetch_repository_blob("react", "react", "abc123", mock_github)
    
    mock_github.fetch_repository_blob.assert_called_once_with("react", "react", "abc123")
    assert isinstance(
        exc_info.value.__cause__,
        ValidationError
    )

def test_fetch_repository_blob_propagates_rate_limit_error(mock_github):
    original_error = GitHubRateLimitError(
        "GitHub API rate limit exceeded"
    )
    mock_github.fetch_repository_blob.side_effect = original_error
    with pytest.raises(
        GitHubRateLimitError,
        match="GitHub API rate limit exceeded"
    ) as exc_info:
        fetch_repository_blob("react", "react", "abc123", mock_github)
    
    mock_github.fetch_repository_blob.assert_called_once_with("react", "react", "abc123")
    assert exc_info.value is original_error


@pytest.mark.parametrize(
    "content, size, expected",
    [
        (
            "cHJpbnQoIkhlbGxvIik=",
            14,
            'print("Hello")'
        ),
        (
            "5L2g5aW9",
            6,
            "你好"
        ),
        (
            "SGVs\nbG8=",
            5,
            "Hello"
        ),
        (
            "SGVs\r\nbG8=",
            5,
            "Hello"
        ),
        (
            "",
            0,
            ""
        ),
        (
            "eCA9IDA=",
            5,
            "x = 0"
        ),
    ]
)
def test_decode_blob_content_success(
    content, size, expected
):
    blob_data = GitHubBlobResponse(
        sha ="abc123",
        size = size,
        encoding = "base64",
        content = content
    )
    result = decode_blob_content(blob_data, "abc123")
    assert isinstance(result, str)
    assert result == expected


@pytest.mark.parametrize(
    "sha, encoding, content, size, expected_message",
    [
        # SHA mismatch
        (
            "xyz789", "base64", "SGVsbG8=", 5,
            "GitHub blob SHA mismatch"
        ),

        # Unsupported encoding
        (
            "abc123", "hex", "48656c6c6f", 5,
            "Unsupported GitHub blob encoding"
        ),

        # Invalid Base64 characters
        (
            "abc123", "base64", "SGVs!!bG8=", 5,
            "GitHub returned invalid Base64 content"
        ),

        # Incorrect Base64 padding
        (
            "abc123", "base64", "SGVsbG8", 5,
            "GitHub returned invalid Base64 content"
        ),

        # Non-ASCII Base64 input
        (
            "abc123", "base64", "你好", 6,
            "GitHub returned invalid Base64 content"
        ),

        # Reported size too large
        (
            "abc123", "base64", "SGVsbG8=", 10,
            "GitHub blob size mismatch"
        ),

        # Reported size too small
        (
            "abc123", "base64", "SGVsbG8=", 3,
            "GitHub blob size mismatch"
        ),

        # Null-byte content
        (
            "abc123", "base64", "QQBC", 3,
            "GitHub blob contains binary content"
        ),

        # Invalid UTF-8
        (
            "abc123", "base64", "//4=", 2,
            "GitHub blob contains invalid UTF-8 content"
        ),
    ]
)
def test_decode_blob_content_rejects_invalid_content(
    sha, encoding, content, size, expected_message
):
    blob_data = GitHubBlobResponse(
        sha = sha,
        size = size,
        encoding = encoding,
        content = content
    )
    with pytest.raises(
        GitHubAPIError,
        match=expected_message
    ):
        decode_blob_content(blob_data, "abc123")