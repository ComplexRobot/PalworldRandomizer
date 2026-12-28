from enum import Enum


# What a report of the page is about, by the name that PageReporter.ts gives it.
class ReportKind(Enum):
    # The report script started in a new load of the page.
    STARTED = "Started"
    # A keydown reached the page.
    KEY_DOWN = "KeyDown"
    # Every listener of the page saw the keydown, which the page canceled or left to the browser.
    KEY_DECIDED = "KeyDecided"
    # A keyup reached the page.
    KEY_UP = "KeyUp"
    # The page got the keyboard focus.
    FOCUS_GAINED = "FocusGained"
    # The page lost the keyboard focus or was closed.
    FOCUS_LOST = "FocusLost"
    # The .NET of the page has loaded, which goes on after the page shows its UI.
    DOTNET_LOADED = "DotNetLoaded"
    # The browser has saved the handle of a game file, so that the next visit finds the file.
    FILE_KEPT = "FileKept"
    # A script of the page threw an uncaught error or left a rejection unhandled, or the app added to its error log.
    ERROR = "Error"
    # The page carried out an order about the contents of the tests, whose state the report tells.
    CONTENTS = "Contents"
    # The page told which icons its database holds, after the app loaded the game data.
    ICONS = "Icons"
    # The page carried out an order to tell its own state.
    STATE = "State"
    # The page carried out an order to tell the state of a control of the app.
    CONTROL = "Control"
    # The page carried out an order to put a text into its local storage.
    SAVED = "Saved"
