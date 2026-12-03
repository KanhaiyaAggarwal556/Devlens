from app.services.repository_service import process_repository
import pytest

@pytest.mark.parametrize(
        "repo_url, expected_owner",
        [
            ("https://github.com/torvalds/linux", "torvalds"),
            ("https://github.com/facebook/react", "facebook"),
            ("https://github.com/vercel/next.js", "vercel"),
            ("https://github.com/python/cpython", "python")
        ]
)
def test_extract_repository_owner(repo_url, expected_owner):
    result = process_repository(repo_url)
    assert result["owner"] == expected_owner


