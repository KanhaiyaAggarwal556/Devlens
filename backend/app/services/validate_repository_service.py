from urllib.parse import urlparse
def validate_repository_url(repo_url:str) -> bool:
    try:
        parsed = urlparse(repo_url)
        segments = [s for s in parsed.path.strip("/").split("/") if s]
        return parsed.scheme == "https" and parsed.hostname == "github.com" and len(segments) == 2 and parsed.port in (None, 443) and not parsed.query and not parsed.fragment
    except ValueError:
        return False