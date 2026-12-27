from abc import ABC, abstractmethod

from cases.contents_state import ContentsState


# Brings contents of the tests into the page of the app, because many parts of its pages are still empty. Contents are a
# box that scrolls and holds a text box, and go by the label of that text box. The app gets no code for them.
class PageContents(ABC):
    # Puts new contents of the name at the start of the one element that shows and matches the CSS selector, such as a
    # page or one of its panels, and returns their state. They stay in that element wherever the app moves it. Their box
    # keeps its height, or grows with its width if asked.
    @abstractmethod
    def put(self, selector: str, name: str, grows: bool = False) -> ContentsState:
        pass

    # The state of the contents of the name as it is after the call, also while they are hidden.
    @abstractmethod
    def read(self, name: str) -> ContentsState:
        pass
