from abc import ABC, abstractmethod


# Takes pictures of the whole screen for a developer to look at. No case reads them.
class ScreenCamera(ABC):
    # Saves a picture of the screen as it is now under a file name made from the name, and returns the file's path.
    @abstractmethod
    def save_picture(self, name: str) -> str:
        pass
