/** What the driver does with the dialogs, the messages and the window of an app without input. */
export interface IWindowControls {
    /** Puts the file into the open dialog as its choice, without the button that closes it. */
    Select(path: string): Promise<void>;

    /** Has the open dialog show the files of the type with the name. */
    ChooseType(name: string): Promise<void>;

    /** Clicks the button with the label in the open message, which the page has no part in. */
    ClickMessageButton(label: string): Promise<void>;

    /** Minimizes the window. */
    Minimize(): Promise<void>;

    /** Brings the minimized window back, as a click in a list of windows does. */
    Restore(): Promise<void>;
}