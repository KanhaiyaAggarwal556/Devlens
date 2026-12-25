from pydantic import ValidationError

from app.clients.github_client import GitHubClient
from app.clients.github_exceptions import GitHubAPIError
from app.schemas.github_schema import (
    GitHubRepositoryTree,
    GitHubBlobResponse
)
import base64
import binascii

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

def fetch_repository_blob(
    owner: str,
    repository: str,
    sha: str,
    github: GitHubClient
) -> GitHubBlobResponse:
    data = github.fetch_repository_blob(
        owner, repository, sha
    )
    try:
        validated_blob = GitHubBlobResponse.model_validate(data)
    except ValidationError as error :
        raise GitHubAPIError("GitHub returned an invalid repository blob response") from error
    return validated_blob

def decode_blob_content(
    blob: GitHubBlobResponse,
    expected_sha: str
) -> str:
    if blob.sha != expected_sha:
        raise GitHubAPIError("GitHub blob SHA mismatch")
    if blob.encoding != "base64":
        raise GitHubAPIError("Unsupported GitHub blob encoding")
    content = blob.content
    normalised_content = content.replace("\n", "").replace("\r", "")
    try:
        decoded_bytes = base64.b64decode(normalised_content, validate=True)
    except (binascii.Error, ValueError) as e:
        raise GitHubAPIError("GitHub returned invalid Base64 content") from e

    if(len(decoded_bytes) != blob.size):
        raise GitHubAPIError("GitHub blob size mismatch")

    if b"\x00" in decoded_bytes:
            raise GitHubAPIError("GitHub blob contains binary content")

    try:
        decoded_text = decoded_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise GitHubAPIError("GitHub blob contains invalid UTF-8 content") from error 
    return decoded_text