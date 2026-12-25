import httpx
import pytest

from app.clients.github_client import GitHubClient

from app.clients.github_exceptions import (
    GitHubRepositoryNotFoundError,
    GitHubAuthenticationError,
    GitHubRateLimitError,
    GitHubTimeoutError,
    GitHubConnectionError,
    GitHubAPIError,
)

def test_fetch_repository_metadata_success():

    expected_data = {
        "id": 10270250,
        "name": "react",
        "full_name": "react/react",
        "language": "JavaScript"
    }

    def handler(request):
        assert request.method == "GET"

        assert str(request.url) == (
            "https://api.github.com/repos/react/react"
        )

        assert request.headers["Authorization"] == (
            "Bearer test-token"
        )

        return httpx.Response(
            status_code=200,
            json=expected_data
        )

    transport = httpx.MockTransport(handler)

    with GitHubClient(
        transport=transport,
        token="test-token"
    ) as github:

        result = github.fetch_repository_metadata(
            "react", "react"
        )

    assert result == expected_data


@pytest.mark.parametrize(
    "status_code, headers, body, expected_exception",
    [
        (
            404, {}, {},
            GitHubRepositoryNotFoundError
        ),
        (
            401, {}, {},
            GitHubAuthenticationError
        ),
        (
            429, {}, {},
            GitHubRateLimitError
        ),
        (
            403,
            {"x-ratelimit-remaining": "0"},
            {},
            GitHubRateLimitError
        ),
        (
            403,
            {"retry-after": "60"},
            {},
            GitHubRateLimitError
        ),
        (
            403,
            {"x-ratelimit-remaining": "4500"},
            {"message": "Secondary rate limit exceeded"},
            GitHubRateLimitError
        ),
        (
            403,
            {"x-ratelimit-remaining": "4500"},
            {"message": "Forbidden"},
            GitHubAPIError
        ),
        (
            500, {}, {},
            GitHubAPIError
        ),
        (
            503, {}, {},
            GitHubAPIError
        ),
    ]
)
def test_github_http_errors(
    status_code,
    headers,
    body,
    expected_exception
):
    def handler(request):
        return httpx.Response(
            status_code=status_code,
            headers=headers,
            json=body
        )

    transport = httpx.MockTransport(handler)

    with GitHubClient(
        transport=transport,
        token="test-token"
    ) as github:

        with pytest.raises(expected_exception):
            github.fetch_repository_metadata(
                "react", "react"
            )


@pytest.mark.parametrize(
    "original_exception, expected_exception",
    [
        (httpx.ReadTimeout, GitHubTimeoutError),
        (httpx.ConnectTimeout, GitHubTimeoutError),
        (httpx.ConnectError, GitHubConnectionError),
        (httpx.ReadError, GitHubConnectionError),
        (httpx.RemoteProtocolError, GitHubAPIError),
    ]
)
def test_github_network_errors(
    original_exception,
    expected_exception
):
    def handler(request):
        raise original_exception(
            "Simulated network failure",
            request=request
        )

    transport = httpx.MockTransport(handler)

    with GitHubClient(
        transport=transport,
        token="test-token"
    ) as github:

        with pytest.raises(expected_exception) as error:
            github.fetch_repository_metadata(
                "react", "react"
            )

    assert isinstance(
        error.value.__cause__,
        original_exception
    )


def test_invalid_json_response():
    def handler(request):
        return httpx.Response(
            status_code=200,
            text="GitHub returned an invalid JSON response"
        )

    transport = httpx.MockTransport(handler)

    with GitHubClient(
        transport=transport,
        token="test-token"
    ) as github:

        with pytest.raises(GitHubAPIError, match="GitHub returned an invalid JSON response"):
            github.fetch_repository_metadata(
                "react", "react"
            )

def test_client_cleanup_on_success():
    def handler(request):
        return httpx.Response(
            status_code=200,
            json={"name": "react"}
        )

    transport = httpx.MockTransport(handler)

    with GitHubClient(
        transport=transport,
        token="test-token"
    ) as github:
        result = github.fetch_repository_metadata(
            "react", "react"
        )
        assert result == {"name":"react"}
        assert github.client.is_closed is False

    assert github.client.is_closed is True

def test_client_cleanup_on_failure():
    def handler(request):
        return httpx.Response(
            status_code=404,
            text = "GitHub resource not found or inaccessible"
        )

    transport = httpx.MockTransport(handler)

    with pytest.raises(
        GitHubRepositoryNotFoundError,
        match = "GitHub resource not found or inaccessible"
    ):
        with GitHubClient(
            transport=transport,
            token="test-token"
        ) as github:
        
            github.fetch_repository_metadata(
                "react", "react"
            )
    assert github.client.is_closed is True

@pytest.mark.parametrize(
    "branch, truncated",
    [
        ("main", False),
        ("master", False),
        ("develop", True),
    ]
)
def test_fetch_repository_tree_success(branch, truncated):
    expected_data = {
        "sha": "root-tree-sha",
        "tree": [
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
        ],
        "truncated": truncated
    }
    def handler(request):
        assert request.method == "GET"
        assert request.url.host == "api.github.com"
        
        assert request.url.path == (
            f"/repos/react/react/git/trees/{branch}"
        )
        assert request.url.params.get("recursive") == "1"
        assert request.headers["Authorization"] == (
            "Bearer test-token"
        )

        return httpx.Response(
            status_code=200,
            json=expected_data
        )
    transport = httpx.MockTransport(handler)
    
    with GitHubClient(
        transport=transport,
        token="test-token"
    ) as github:

        result = github.fetch_repository_tree(
            "react", "react", branch
        )

    assert result == expected_data

def test_fetch_repository_blob_success():
    mock_response = {
        "sha": "abc123",
        "size": 14,
        "encoding": "base64",
        "content": "cHJpbnQoIkhlbGxvIik=",
        "url": "https://api.github.com/repos/react/react/git/blobs/abc123"
    }
    def handler(request:httpx.Request)-> httpx.Response:
        assert request.method == "GET"
        assert request.url.host == "api.github.com"
        
        assert request.url.path == (
            "/repos/react/react/git/blobs/abc123"
        )
        assert request.headers["Authorization"] == (
            "Bearer test-token"
        )
        assert not request.url.query
        return httpx.Response(
            status_code=200,
            json=mock_response
        )
    transport = httpx.MockTransport(handler)
    with GitHubClient(
        transport=transport,
        token="test-token"
    ) as github:

        result = github.fetch_repository_blob(
            "react", "react", "abc123"
        )

    assert result == mock_response