from cases.locators import Locators
from driver.app_data import CLOSE_MESSAGE
from driver.session import Session


# Closes each message of the app, because messages can cover the controls of Setup. Waits for the end of each for at
# most the seconds.
def close_messages(session: Session, limit_seconds: float) -> None:
    while messages := Locators(session.read_controls()).named(CLOSE_MESSAGE):
        session.actions.click(messages[0].bounds.center)
        session.waits.wait_until("close a message", f"fewer than {len(messages)} messages",
            lambda: len(Locators(session.read_controls()).named(CLOSE_MESSAGE)),
            lambda count: count < len(messages), limit_seconds)
