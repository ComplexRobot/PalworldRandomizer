import type { ILibrary } from "./ILibrary.ts";
import type { ILicenseFile } from "./ILicenseFile.ts";
import type { INotice } from "./INotice.ts";
import { ReadJson } from "./ReadJson.ts";

/** The license that the app takes when a library offers a choice with it. */
const _preferred = "MIT";

/** The names of files with the license of the library itself, not only a notice. */
const _ownLicense = /licen[sc]e|^copying/i;

/** The names of files with the notices of what the library holds of others. */
const _thirdParty = /third.?party/i;

/** The licenses under which who passes the library on says where its source code is. */
const _sourceLicense = /\b(?:AGPL|CDDL|CECILL|EPL|EUPL|GPL|LGPL|MPL|OSL)-/;

/** The line of a text of the SPDX list that has blanks for the year and the holder, with the empty lines below it. */
const _blankCopyright = /^copyright .*(?:<year>|\[(?:year|xxxx)\]|year by|\.{3}).*\n+/im;

/** Whether the user of the library may take one of several licenses. */
function IsChoice(license: string): boolean {
    return / OR |\//.test(license) && !license.includes(" AND ");
}

/** The SPDX names of the licenses whose texts the notice of the library needs. */
function NeededLicenses(license: string): readonly string[] {
    const names = license.split(/ OR | AND |\//).map(name => name.replace(/[()]/g, "").trim());

    if (!IsChoice(license)) {
        return [...new Set(names)];
    }

    return names.includes(_preferred) ? [_preferred] : names.slice(0, 1);
}

/** The text of the license from the SPDX list without its blank copyright line. Throws when the list lacks it. */
async function SpdxText(library: ILibrary, license: string): Promise<string> {
    const path = `node_modules/spdx-license-list/licenses/${license}.json`;

    try {
        return (await ReadJson(path)).Field("licenseText").Text().replace(_blankCopyright, "").trim();
    } catch (error: unknown) {
        throw new Error(`${library.Title} has no license file, and SPDX has no text of its license ${license}.`,
            { cause: error });
    }
}

/**
 * Whether the file holds the license of the library itself, not only the notices of others. A license in a subfolder
 * covers what the library holds of others there.
 */
function IsOwnLicense(file: ILicenseFile): boolean {
    return _ownLicense.test(file.Name) && !_thirdParty.test(file.Name) && !file.Name.includes("/");
}

/** The files with the license of the library itself, or of a choice only those with the preferred license. */
function OwnLicenses(library: ILibrary): readonly ILicenseFile[] {
    const files = library.Files.filter(IsOwnLicense);
    const preferred = files.filter(file => file.Name.toUpperCase().includes(_preferred));
    return IsChoice(library.License) && preferred.length > 0 ? preferred : files;
}

/** The line that names the library, its license and, where the license asks for it, the address of its source code. */
function NameLine(library: ILibrary): string {
    if (!_sourceLicense.test(library.License)) {
        return `${library.Title} (${library.License})`;
    }

    if (library.Source === "") {
        throw new Error(`${library.Title} is under ${library.License} and names no address of its source code.`);
    }

    return `${library.Title} (${library.License}), source code: ${library.Source}`;
}

/**
 * The notices of the library: its license and the other notices in its files. A library without a license file gets the
 * text of the SPDX list, which names no holder, so the line with its name gives the copyright. Throws when nothing says
 * who holds it.
 */
export async function LibraryNotices(library: ILibrary): Promise<readonly INotice[]> {
    const name = NameLine(library);
    const own = OwnLicenses(library);
    const others = library.Files.filter(file => !IsOwnLicense(file));
    const notices = [...own, ...others].map(file => ({ Name: name, Text: file.Text }));

    if (own.length > 0) {
        return notices;
    }

    if (library.Copyright === "") {
        throw new Error(`${library.Title} has no license file, and nothing says who holds its copyright.`);
    }

    const holder = `${name}, ${library.Copyright}`;
    const texts = await Promise.all(NeededLicenses(library.License).map(license => SpdxText(library, license)));
    return [...texts.map(text => ({ Name: holder, Text: text })), ...notices];
}