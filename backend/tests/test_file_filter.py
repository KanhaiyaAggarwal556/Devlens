import pytest

from app.schemas.github_schema import (
    GitHubTreeEntry,
    GitHubRepositoryTree,
)

from app.utils.file_filter import (
    MAX_FILE_SIZE_BYTES,
    is_eligible_file,
    select_repository_files,
)

@pytest.mark.parametrize(
    "path, entry_type, mode, size, expected",
    [
        # Supported extensions and filenames
        ("src/main.py", "blob", "100644", 2400, True),
        ("src/APP.PY", "blob", "100644", 2400, True),
        ("Dockerfile", "blob", "100644", 500, True),
        (".gitignore", "blob", "100644", 500, True),

        # Executable file
        ("scripts/start.sh", "blob", "100755", 500, True),

        # Directory exclusions
        ("node_modules/index.js", "blob", "100644", 1000, False),
        ("src/NODE_MODULES/index.js", "blob", "100644", 1000, False),
        ("src/node_modules_helper.py", "blob", "100644", 1000, True),

        # Filename exclusion
        ("package-lock.json", "blob", "100644", 1000, False),

        # Pattern exclusions
        ("src/react.min.js", "blob", "100644", 1000, False),
        (".env.production", "blob", "100644", 500, False),

        # Unsupported extension
        ("assets/logo.png", "blob", "100644", 1000, False),

        # Symbolic link
        ("src/link.py", "blob", "120000", 24, False),

        # Directory and submodule
        ("src", "tree", "040000", None, False),
        ("vendor_library", "commit", "160000", None, False),

        # Unknown Git mode
        ("src/main.py", "blob", "999999", 1000, False),

        # Size validation
        ("src/main.py", "blob", "100644", None, False),
        ("src/main.py", "blob", "100644", 0, False),
        ("src/main.py", "blob", "100644", 1, True),
        ("src/main.py", "blob", "100644", MAX_FILE_SIZE_BYTES, True),
        ("src/main.py", "blob", "100644", MAX_FILE_SIZE_BYTES + 1, False),
    ],
)
def test_is_eligible_file(
    path, entry_type, mode, size, expected
):
    entry = GitHubTreeEntry(
        path = path,
        type = entry_type,
        mode = mode,
        sha = "hj",
        size = size
        
    )
    result = is_eligible_file(entry)
    assert result is expected 

@pytest.mark.parametrize("truncated", [False, True])
def test_select_repository_files(truncated):
    entries = [
        GitHubTreeEntry(
            path="src/main.py",
            type="blob",
            mode="100644",
            sha="sha-1",
            size=2400,
        ),
        GitHubTreeEntry(
            path="node_modules/index.js",
            type="blob",
            mode="100644",
            sha="sha-2",
            size=1000,
        ),
        GitHubTreeEntry(
            path="README.md",
            type="blob",
            mode="100644",
            sha="sha-3",
            size=500,
        ),
        GitHubTreeEntry(
            path="assets/logo.png",
            type="blob",
            mode="100644",
            sha="sha-4",
            size=1000,
        ),
        GitHubTreeEntry(
            path="src/APP.PY",
            type="blob",
            mode="100644",
            sha="sha-5",
            size=1500,
        ),
    ]

    repository_tree = GitHubRepositoryTree(
        sha = "asf23",
        tree = entries,
        truncated = truncated
    )
    original_tree = repository_tree.model_dump()

    result = select_repository_files(repository_tree)
    expected = expected = [
        entries[0],
        entries[2],
        entries[4],
    ]
    assert result == expected
    assert repository_tree.model_dump() == original_tree

def test_select_repository_files_empty_tree():
    repository_tree =GitHubRepositoryTree(
        sha = "absc12",
        tree = [],
        truncated = False
    ) 
    result = select_repository_files(repository_tree)
    assert result == []

def test_select_repository_files_no_eligible_entries():
    entries = [
        GitHubTreeEntry(
            path="node_modules/index.js",
            type="blob",
            mode="100644",
            sha="sha-1",
            size=1000,
        ),
        GitHubTreeEntry(
            path="assets/logo.png",
            type="blob",
            mode="100644",
            sha="sha-2",
            size=1500,
        ),
    ]
    repository_tree =GitHubRepositoryTree(
        sha = "absc12",
        tree = entries,
        truncated = False
    ) 
    result = select_repository_files(repository_tree)
    assert result == []