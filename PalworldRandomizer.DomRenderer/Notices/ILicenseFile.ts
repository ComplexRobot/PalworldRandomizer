/** A file with a license text or a notice. */
export interface ILicenseFile {
    /** The name of the file, after the path of its folder when that is a subfolder of the library. */
    readonly Name: string;

    /** What the file holds. */
    readonly Text: string;
}