import pytest
from app.utils.url_utils import normalize_repository_url

@pytest.mark.parametrize(
    "repo_url, expected_url",
    [
        # Already normalized
        (
            "https://github.com/facebook/react",
            "https://github.com/facebook/react"
        ),

        # Case normalization
        (
            "https://github.com/Facebook/React",
            "https://github.com/facebook/react"
        ),
        (
            "https://GITHUB.COM/FACEBOOK/REACT",
            "https://github.com/facebook/react"
        ),

        # Trailing slash
        (
            "https://github.com/facebook/react/",
            "https://github.com/facebook/react"
        ),

        # Git suffix
        (
            "https://github.com/facebook/react.git",
            "https://github.com/facebook/react"
        ),
        (
            "https://github.com/facebook/react.GIT",
            "https://github.com/facebook/react"
        ),

        # Explicit HTTPS port
        (
            "https://github.com:443/facebook/react",
            "https://github.com/facebook/react"
        ),

        # Multiple transformations
        (
            "https://GITHUB.COM:443/Facebook/React.GIT/",
            "https://github.com/facebook/react"
        ),

        # Preserve valid special characters
        (
            "https://github.com/My-Org/My_Project",
            "https://github.com/my-org/my_project"
        ),
        (
            "https://github.com/nodejs/Node.js.git",
            "https://github.com/nodejs/node.js"
        ),
        (
            "https://github.com/facebook/.github",
            "https://github.com/facebook/.github"
        ),
    ]
)
def test_normalize_repository_url(repo_url, expected_url):
    result = normalize_repository_url(repo_url)
    assert result == expected_url

@pytest.mark.parametrize(
    "repo_url",
    [
        "https://github.com/facebook/react",
        "https://github.com/Facebook/React.GIT/",
        "https://github.com:443/facebook/react",
        "https://github.com/My-Org/My_Project",
        "https://github.com/nodejs/Node.js.git",
    ]
)
def test_normalization_idempotency(repo_url):
    result = normalize_repository_url(repo_url)
    expected= normalize_repository_url(result)
    assert result == expected