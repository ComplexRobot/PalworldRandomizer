from abc import ABC, abstractmethod


# Changes the local storage of the page of the app.
class PageStorage(ABC):
    # Puts the text into the entry of the name.
    @abstractmethod
    def save_text(self, name: str, text: str) -> None:
        pass
