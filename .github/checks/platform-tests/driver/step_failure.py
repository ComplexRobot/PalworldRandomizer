# A step of a case whose expected state did not come about. The message names the step, the expected state and the
# state last observed, which observed also holds.
class StepFailure(AssertionError):
    # Builds the message from the step, the expected state and the state last observed.
    def __init__(self, step: str, expected: str, observed: str) -> None:
        super().__init__(f"{step}: expected {expected}; last observed {observed}")
        self.observed = observed
