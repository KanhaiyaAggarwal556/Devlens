from urllib.parse import urlparse
import re

def validate_repository_url(repo_url:str) -> bool:
    try:
        if (any(char.isspace() or ord(char)<32 or ord(char)==127 for char in repo_url) 
            or "?" in repo_url 
            or "#" in repo_url
            or ";" in repo_url
            or not repo_url.isascii()
        ):
            return False
        parsed = urlparse(repo_url)
        segments = (parsed.path.removeprefix("/").removesuffix("/").split("/"))
        if len(segments) != 2:
            return False
        owner_pattern = r"[a-zA-Z0-9-]{1,39}"
        name_pattern = r"[a-zA-Z0-9_.-]{1,100}"
        owner = segments[0]
        name = segments[1].lower().removesuffix(".git")
        return (parsed.scheme == "https"
            and parsed.netloc.lower() in ("github.com", "github.com:443")
            and not name.endswith(".git")
            and not owner.startswith("-")
            and not owner.endswith("-")
            and "--" not in owner
            and bool(re.fullmatch(owner_pattern, owner))
            and bool(re.fullmatch(name_pattern, name))
            and not bool(re.fullmatch(r"\.+", name))
        )
    except ValueError:
        return False