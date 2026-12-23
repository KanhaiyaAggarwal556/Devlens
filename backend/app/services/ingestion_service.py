from pydantic import ValidationError

from app.clients.github_client import GitHubClient
from app.clients.github_exceptions import GitHubAPIError
from app.schemas.github_schema import GitHubRepositoryTree

def fetch_repository_tree(
    owner: str,
    repository: str,
    branch: str,
    github: GitHubClient
) -> GitHubRepositoryTree:
    data = github.fetch_repository_tree(
        owner, repository, branch
    )
    try:
        validated_tree = GitHubRepositoryTree.model_validate(data)
    except ValidationError as error :
        raise GitHubAPIError("GitHub returned an invalid repository tree response") from error
    return validated_tree
