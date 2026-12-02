class OMRValidationError(ValueError):
    """Invalid OMR input or configuration, with a stable integration error code."""

    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(f"{code}: {message}")
