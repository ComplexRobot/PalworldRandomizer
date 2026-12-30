/** The letters of the orders that each probe takes, with the names of native/ProbeOrder.rs. */
export const ProbeOrder = {
    /** Runs a script in the world of the probe. */
    Evaluate: "E",

    /** Runs a script in the world of the app. */
    EvaluateInApp: "A",

    /** Sends the steps of input. */
    SendInput: "I",

    /** Waits until the app handled all input before it. On Linux the last move of the pointer can come later. */
    Settle: "S",

    /** Selects the file of a path in the open dialog. */
    SelectFile: "C",

    /** Has the open dialog show the files of the type with a name. */
    ChooseType: "T",

    /** Clicks the button with a label in the open message. */
    ClickButton: "B",

    /** Minimizes the window. */
    Minimize: "M",

    /** Brings the minimized window back. */
    Restore: "R",

    /** Brings the app to the front. */
    BringToFront: "F",

    /** Tells the kind of the control at a point of the screen. */
    TellKind: "H",

    /** Tells the number of the process that runs the page. */
    TellPageProcess: "W",
} as const;