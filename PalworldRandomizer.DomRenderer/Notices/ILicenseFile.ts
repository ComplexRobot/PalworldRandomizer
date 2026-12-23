/** A file with a license text or a notice. */
export interface ILicenseFile {
    /** The name of the file. */
    readonly Name: string;

    /** What the file holds. */
    readonly Text: string;
}