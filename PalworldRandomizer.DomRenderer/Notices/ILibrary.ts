import type { ILicenseFile } from "./ILicenseFile.ts";

/** Something of others that the app ships: a library, a font or a set of pictures. */
export interface ILibrary {
    /** The name, with the version if it has one. */
    readonly Title: string;

    /** The license as an SPDX expression, or OwnLicense. */
    readonly License: string;

    /** Who holds the copyright, or an empty text. */
    readonly Copyright: string;

    /** The address of the source code, or an empty text. */
    readonly Source: string;

    /** The files with its licenses and notices. */
    readonly Files: readonly ILicenseFile[];
}