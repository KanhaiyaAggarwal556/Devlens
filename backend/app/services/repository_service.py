from urllib.parse import urlparse
from app.services.validate_repository_service import validate_repository_url



def process_repository(repo_url: str):
    if(not validate_repository_url(repo_url)):
        raise ValueError("Invalid repository URL")
    
    parsed = urlparse(repo_url)
    segments = [s for s in parsed.path.strip("/").split("/") if s]
    owner_name = segments[0]
    repository_name = segments[1]
    return {
        "repo_url": repo_url,
        "owner": owner_name,
        "repository": repository_name
    }