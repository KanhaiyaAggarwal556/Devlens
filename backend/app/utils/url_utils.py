from urllib.parse import urlparse

def normalize_repository_url(repo_url:str)->str:
    parsed = urlparse(repo_url)
    segments = [s for s in parsed.path.strip("/").split("/") if s]
    owner = segments[0].lower()
    name = segments[1].lower().removesuffix(".git")
    return f"https://github.com/{owner}/{name}"
