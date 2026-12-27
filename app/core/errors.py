class AppError(Exception):
    def __init__(self, code: str, message: str, status: int):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status

def not_found():
    return AppError("session_not_found", "Chat session not found.", 404)

def conflict():
    return AppError("session_changed", "This chat changed during generation. Reload the history and try again.", 409)
