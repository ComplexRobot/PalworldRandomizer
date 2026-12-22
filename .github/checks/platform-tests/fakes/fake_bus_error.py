DOMAIN = "atspi_error"
GONE_CODE = 0
ANSWER_CODE = 1


# An error as libatspi reports it through PyGObject: with the code 0 for a control that it knows to be gone, and with
# the code 1 and the app's text for an error that the app answers.
class FakeBusError(Exception):
    # Holds the text and the code.
    def __init__(self, message: str, code: int = ANSWER_CODE) -> None:
        super().__init__(message)
        self.domain = DOMAIN
        self.code = code
        self.message = message
