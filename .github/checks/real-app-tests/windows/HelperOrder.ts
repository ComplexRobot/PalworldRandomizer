/** The letters of the orders that only the helper of Windows takes, with the names of native/Windows/HelperOrder.rs. */
export const HelperOrder = {
    /** Tells of the windows of a process from now on. */
    Watch: "W",

    /** Gives what the open message says. */
    ReadMessage: "Q",

    /** Brings the window to the front. */
    BringToFront: "F",

    /** Gives the processes that the app started. */
    ListProcesses: "P",

    /** Tells whether the app crashes now, with 1 or 0. */
    TellCrash: "J",

    /** Ends the app with those processes. */
    EndProcesses: "K",

    /** Stops a process. */
    StopProcess: "Z",

    /** Lets a stopped process go on. */
    ContinueProcess: "Y",

    /** Opens the file that a pattern finds, so that no program can rename or remove it. */
    HoldFile: "O",

    /** Closes that file. */
    ReleaseFile: "X",

    /** Turns the contrast theme of Windows on or off. */
    SetContrast: "V",

    /** Sets the scale of the display. */
    SetScale: "G",

    /** Gives the part of the window at each of some points. */
    TellParts: "H",

    /** Gives the kind of the window at a point. */
    TellKind: "N",

    /** Gives the windows above that of the app. */
    ListAbove: "U",

    /** Shows or hides the window of the drags. */
    ShowSource: "D",
} as const;