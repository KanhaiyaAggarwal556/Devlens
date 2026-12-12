class GitHubError(Exception):
    pass


class GitHubRepositoryNotFoundError(GitHubError):
    pass


class GitHubAuthenticationError(GitHubError):
    pass


class GitHubRateLimitError(GitHubError):
    pass


class GitHubTimeoutError(GitHubError):
    pass


class GitHubConnectionError(GitHubError):
    pass


class GitHubAPIError(GitHubError):
    pass