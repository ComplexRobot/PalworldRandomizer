from driver.screen_camera import ScreenCamera


# Notes each picture in the events and saves none.
class FakeCamera(ScreenCamera):
    # Notes in the events.
    def __init__(self, events: list[str]) -> None:
        self._events = events

    # Notes the picture and returns a path made of the name.
    def save_picture(self, name: str) -> str:
        self._events.append("save picture")
        return f"{name}.png"
