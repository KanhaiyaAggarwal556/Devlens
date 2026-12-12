from app.services.validate_repository_service import validate_repository_url
import pytest


@pytest.mark.parametrize(
    "repo_url, expected_validity",
    [
        # Positive testing
        ("https://github.com/torvalds/linux", True),
        ("https://github.com/facebook/react", True),
        ("https://github.com/Facebook/React.GIT", True),
        ("https://github.com:443/facebook/react", True),
        ("https://github.com/user/repo/", True),

        # Negative testing
        ("http://github.com/facebook/react", False),
        ("https://gitlab.com/facebook/react", False),
        ("https://github.com/facebook//react/", False),
        ("https://github.com//repo", False),
        ("https://github.com/facebook/react.git.git", False),
        ("https://github.com/facebook/react?", False),

        # Boundary testing
        (f"https://github.com/{'a' * 39}/react", True),
        (f"https://github.com/{'a' * 40}/react", False),
        ("https://github.com/facebook/" + "a" * 100, True),
        ("https://github.com/facebook/" + "a" * 101, False),

        # Authority validation
        ("https://github.com:8080/facebook/react", False),
        ("https://github.com:/facebook/react", False),
        ("https://user@github.com/facebook/react", False),
        ("https://github.com.evil.com/facebook/react", False),

        # Naming restrictions
        ("https://github.com/-facebook/react", False),
        ("https://github.com/facebook-/react", False),
        ("https://github.com/face--book/react", False),
        ("https://github.com/face_book/react", False),
        ("https://github.com/facebook/...", False),
        ("https://github.com/facebook/.git", False),
        ("https://github.com/facebook/node.js", True),
        ("https://github.com/facebook/my_project", True),

        # Regression testing
        ("https://github.com/facebook/react#", False),
        ("https://github.com/facebook/react;foo", False),
        ("https://github.com/facebook/react;", False),
        ("https://github.com/facebook/K", False),
        ("https://github.com/face\nbook/react", False),
        ("https://github.com/face book/react", False),
        ("", False),
    ]
)
def test_validate_repository_url(repo_url, expected_validity):
    result = validate_repository_url(repo_url)
    assert result is expected_validity