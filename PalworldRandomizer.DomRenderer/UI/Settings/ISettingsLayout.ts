/** What the user opened, scrolled and switched on the Settings page, which the app does not save. */
export interface ISettingsLayout {
    /** Whether the section of the licenses is open. */
    readonly AreLicensesOpen: boolean;

    /** How far the text of the licenses is scrolled down, in CSS pixels. */
    readonly LicensesTop: number;

    /** Whether the dialog for a game file shows all files, for a host whose dialog has no such choice of its own. */
    readonly ShowsAllFiles: boolean;
}