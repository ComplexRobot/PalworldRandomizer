from collections.abc import Callable

# A wait, a hold or a settle of CaseContext: takes the step, the expected state, how to read the state and whether to
# accept it, and returns the state.
type StateCheck[Value] = Callable[[str, str, Callable[[], Value], Callable[[Value], bool]], Value]
