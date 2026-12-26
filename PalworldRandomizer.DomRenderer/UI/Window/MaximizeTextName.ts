/** The name of the text of what maximizes the window, or restores it while it is maximized. */
export function MaximizeTextName(isMaximized: boolean): string {
    return isMaximized ? "RestoreButtonName" : "MaximizeButtonName";
}