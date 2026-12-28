from enum import Enum


# What an order of the tests asks of the page, by the name that OrderDispatcher.ts gives it.
class OrderKind(Enum):
    # To put new contents into an element of the page and to tell their state.
    PUT = "Put"
    # To tell the state of contents.
    READ = "Read"
    # To tell the state of the page itself.
    STATE = "State"
    # To tell the state of a control of the app.
    CONTROL = "Control"
    # To put a text into the local storage of the page.
    SAVE = "Save"
