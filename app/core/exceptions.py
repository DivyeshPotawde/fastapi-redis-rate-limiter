
class RateLimitExceededException(Exception):
    """Raised when a user's rate limit is exceeded."""

    def __init__(self, retry_after: int, headers: dict):
        self.retry_after = retry_after
        self.headers = headers
        super().__init__("Rate limit exceeded")


class InvalidAPIKeyException(Exception):
    """Raised when API key is invalid or missing."""

    pass


class AdminAccessDeniedException(Exception):
    """Raised when a normal user tries to access admin resources."""

    pass
