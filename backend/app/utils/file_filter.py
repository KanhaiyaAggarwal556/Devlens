MAX_FILE_SIZE_BYTES = 256 * 1024

ALLOWED_FILE_MODES = {
    "100644",
    "100755"
}

ALLOWED_EXTENSIONS = {
    # Python
    ".py", ".pyi",

    # JavaScript and TypeScript
    ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs",

    # Java and Kotlin
    ".java", ".kt", ".kts",

    # C and C++
    ".c", ".cpp", ".h", ".hpp", ".cc",

    # Other programming languages
    ".go", ".rs", ".rb", ".php", ".cs", ".swift",

    # Frontend
    ".html", ".css", ".scss", ".sass", ".vue", ".svelte",

    # Documentation
    ".md", ".rst", ".txt", ".mdx",

    # Configuration
    ".json", ".yaml", ".yml", ".toml", ".ini", ".xml", ".cfg",

    # Database
    ".sql", ".prisma",

    # Scripting
    ".sh", ".bash", ".ps1"
}

ALLOWED_FILENAMES = {
    "dockerfile",
    "makefile",
    "jenkinsfile",
    "procfile",
    "readme",
    "license",
    ".gitignore",
    ".dockerignore",
    ".editorconfig"
}

EXCLUDED_DIRECTORIES = {
    "node_modules",
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    "vendor",
    "coverage",
    ".next",
    ".nuxt",
    ".cache",
    ".pytest_cache",
    "target"
}

EXCLUDED_FILENAMES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "pipfile.lock",
    "cargo.lock",
    "composer.lock",
    ".env",
    "credentials.json",
    "secrets.json"
}

EXCLUDED_PATTERNS = {
    "*.min.js",
    "*.min.css",
    "*.bundle.js",
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx"
}

from pathlib import PurePosixPath
from fnmatch import fnmatchcase
from app.schemas.github_schema import (
    GitHubTreeEntry,
    GitHubRepositoryTree
)

def is_eligible_file(entry: GitHubTreeEntry) -> bool:
    if (
        entry.type != "blob"
        or entry.mode not in ALLOWED_FILE_MODES
        or entry.size is None
        or entry.size == 0
        or entry.size > MAX_FILE_SIZE_BYTES
    ):
        return False

    path = PurePosixPath(entry.path)
    filename = path.name.lower()
    parent_parts = path.parent.parts
    extension = path.suffix.lower()

    for directory in parent_parts:
        if directory.lower() in EXCLUDED_DIRECTORIES:
            return False

    if filename in EXCLUDED_FILENAMES:
        return False

    if any(fnmatchcase(filename, pattern) for pattern in EXCLUDED_PATTERNS):
        return False

    return extension in ALLOWED_EXTENSIONS or filename in ALLOWED_FILENAMES

def select_repository_files(repository_tree: GitHubRepositoryTree)-> list[GitHubTreeEntry]:
    allowed_entry = [i for i in repository_tree.tree if is_eligible_file(i)]
    return allowed_entry
