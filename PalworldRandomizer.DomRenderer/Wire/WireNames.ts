/** The roles of the elements, which give the looks of their nodes, as the messages name them. */
export const ElementRoles = [
    "Plain", "AppIcon", "Flag", "SmallSymbol", "LargeSymbol", "Mark", "FlatButton", "SmallFlatButton", "LargeButton",
    "Tab", "StripButton", "WindowButtons", "WindowButton", "Toolbar", "TitleRow", "Badge", "Caption", "Paragraph",
    "Strong", "Heading", "Description", "PageTitle", "PageColumn", "StatusBar", "ToastStack", "Toast",
] as const;

/** The ways in which a container puts its children, as the messages name them. */
export const ContainerDirections = ["Horizontal", "Vertical", "Layers"] as const;

/** The edges of its button that a pop-up lines up with, as the messages name them. */
export const PopUpAlignments = ["Left", "Right"] as const;

/** The keys that a renderer reports to the shell input, every other key as Other, as the messages name them. */
export const ShellKeys = [
    "LetterT", "LetterW", "Tab", "Left", "Right", "Up", "Down", "BrowserBack", "BrowserForward", "Digit1", "Digit2",
    "Digit3", "Digit4", "Digit5", "Digit6", "Digit7", "Digit8", "Digit9", "Escape", "OpenBracket", "CloseBracket",
    "Other",
] as const;

/** The modifier keys, each one alone, as the messages name them. */
export const ShellKeyModifiers = ["Control", "Shift", "Alt", "Command"] as const;

/** The buttons of a mouse or another pointer, as the messages name them. */
export const PointerButtons = ["Left", "Middle", "Right", "Back", "Forward"] as const;