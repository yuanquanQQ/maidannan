from typing import Any


class AppError(Exception):
    def __init__(
        self,
        code: str,
        status_code: int = 400,
        message: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.code = code
        self.status_code = status_code
        self.message = message or code
        self.details = details or {}
        super().__init__(self.message)