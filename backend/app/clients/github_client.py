import httpx
from dotenv import load_dotenv
import os
from app.clients.github_exceptions import (
    GitHubRepositoryNotFoundError,
    GitHubAuthenticationError,
    GitHubRateLimitError,
    GitHubTimeoutError,
    GitHubConnectionError,
    GitHubAPIError,
)

load_dotenv()

GITHUB_API_BASE_URL = "https://api.github.com"
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")


GITHUB_HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28"
}


class GitHubClient:

    def __init__(
        self,
        transport: httpx.BaseTransport | None = None,
        token: str | None = None
    ):
        if not (token if token is not None else GITHUB_TOKEN):
            raise RuntimeError("GITHUB_TOKEN is not configured")
        headers = GITHUB_HEADERS.copy()

        if token is not None:
            headers["Authorization"] = f"Bearer {token}"

        self.client = httpx.Client(
            base_url=GITHUB_API_BASE_URL,
            headers=headers,
            timeout=10.0,
            follow_redirects=True,
            transport=transport
        )
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def _request(self, endpoint: str) -> dict:

        try:
            response = self.client.get(endpoint)

            response.raise_for_status()

        except httpx.TimeoutException as error:
            raise GitHubTimeoutError(
                "GitHub API request timed out"
            ) from error

        except httpx.NetworkError as error:
            raise GitHubConnectionError(
                "Network communication with GitHub failed"
            ) from error

        except httpx.HTTPStatusError as error:
            status_code = error.response.status_code
            headers = error.response.headers

            if status_code == 404:
                raise GitHubRepositoryNotFoundError(
                    "GitHub resource not found or inaccessible"
                ) from error

            if status_code == 401:
                raise GitHubAuthenticationError(
                    "GitHub authentication failed"
                ) from error

            if status_code == 429 or (
                status_code == 403 and (
                    headers.get("x-ratelimit-remaining") == "0"
                    or headers.get("retry-after") is not None
                    or "secondary rate limit" in error.response.text.lower()
                )
            ):
                raise GitHubRateLimitError(
                    "GitHub API rate limit exceeded"
                ) from error

            raise GitHubAPIError(
                f"GitHub API returned HTTP {status_code}"
            ) from error

        except httpx.RequestError as error:
            raise GitHubAPIError(
                "GitHub API request failed"
            ) from error

        try:
            return response.json()

        except ValueError as error:
            raise GitHubAPIError(
                "GitHub returned an invalid JSON response"
            ) from error
        
    def fetch_repository_metadata(
        self, owner: str, repository: str
    ) -> dict:

        return self._request(
            f"/repos/{owner}/{repository}"
        )
    def fetch_repository_tree(
        self,
        owner: str,
        repository: str,
        branch: str
    ) -> dict:
        return self._request(
            f"/repos/{owner}/{repository}/git/trees/{branch}?recursive=1"
        )
    def fetch_repository_blob(
        self,
        owner: str,
        repository: str,
        sha: str
    ) -> dict:
        return self._request(
            f"/repos/{owner}/{repository}/git/blobs/{sha}"
        )
    def close(self):
        self.client.close()