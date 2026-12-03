from app.services.validate_repository_service import validate_repository_url
import pytest


@pytest.mark.parametrize(
    "repo_url, expected_validity",
    [
        ("https://github.com/torvalds/linux",	True),
        ("https://github.com/facebook/react",	True),
        ("http://github.com/user/repo",	False),
        ("https://gitlab.com/user/repo",	False),
        ("random-string",	False),
        ("https://github.com//",	False),
        ("https://github.com/user/",	False),
        ("https://github.com//repo",	False),
        ("https://github.com/user/repo/",	True),
    ]
)
def test_extract_repository_url(repo_url, expected_validity):
    result = validate_repository_url(repo_url)
    assert result == expected_validity