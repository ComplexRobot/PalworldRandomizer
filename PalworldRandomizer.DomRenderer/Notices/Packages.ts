import { readdir } from "node:fs/promises";
import { basename, dirname, join } from "node:path";
import type { ILibrary } from "./ILibrary.ts";
import { JsonValue } from "./JsonValue.ts";
import { LicenseFileName, ReadLicenseFiles, ReadText } from "./LicenseFiles.ts";
import { ParseMarkup } from "./Markup.ts";
import { OwnLicense } from "./OwnLicense.ts";

/** A license that the check of the NuGet packages takes for one whose own file only links to it. */
interface INamedLicense {
    /** The name of the package. */
    readonly Id: string;

    /** The version of the package. */
    readonly Version: string;

    /** The license, as an SPDX expression. */
    readonly License: string;
}

/** The file of the licenses that the check of the NuGet packages takes by name. */
const _namedLicenses = "../.github/checks/NuGetLicenses.json";

/** The path of the file that describes the package in whose folder, at any depth, the path lies. */
async function FindDescription(path: string, folder: string): Promise<string> {
    const name = (await readdir(folder)).find(file => file.toLowerCase().endsWith(".nuspec"));

    if (name !== undefined) {
        return join(folder, name);
    }

    const parent = dirname(folder);

    if (parent === folder) {
        throw new Error(`The app ships files of ${path}, which lies in no NuGet package.`);
    }

    return FindDescription(path, parent);
}

/** The licenses that the check of the NuGet packages takes by name. */
async function ReadNamedLicenses(): Promise<readonly INamedLicense[]> {
    return JsonValue.Parse(_namedLicenses, await ReadText(_namedLicenses)).Items().map(entry => ({
        Id: entry.Field("Id").Text(), Version: entry.Field("Version").Text(), License: entry.Field("License").Text(),
    }));
}

/** The package that the file describes. Throws when neither the package nor the check names its license. */
async function ReadPackage(description: string, named: readonly INamedLicense[]): Promise<ILibrary> {
    const document = ParseMarkup(await ReadText(description), "text/xml");
    const [id = "", version = "", license = "", copyright = "", authors = "", project = ""] =
        ["id", "version", "license", "copyright", "authors", "projectUrl"]
            .map(name => document.querySelector(`metadata > ${name}`)?.textContent.trim() ?? "");
    const files = await ReadLicenseFiles(dirname(description));
    const isFile = document.querySelector("metadata > license")?.getAttribute("type") === "file";
    const namedLicense = named.find(entry => entry.Id === id && entry.Version === version)?.License ?? "";
    const spdxLicense = isFile ? OwnLicense : license || namedLicense;

    if (spdxLicense === "") {
        throw new Error(`${description} names no license of ${id} ${version}, and neither does ${_namedLicenses}.`);
    }

    const isRead = files.some(file => file.Name === basename(license));
    const ownFile = isFile && !isRead
        ? [{ Name: LicenseFileName, Text: await ReadText(join(dirname(description), license)) }] : [];
    return {
        Title: `${id} ${version}`,
        License: spdxLicense,
        Copyright: copyright || `Copyright ${authors}`,
        Source: document.querySelector("metadata > repository")?.getAttribute("url") ?? project,
        Files: [...files, ...ownFile],
    };
}

/** The NuGet packages from which the files come, whose paths the list holds, one on a line. */
export async function ReadPackages(list: string): Promise<readonly ILibrary[]> {
    const folders = new Set((await ReadText(list)).split("\n").map(file => dirname(file)));
    const descriptions = new Set(await Promise.all(Array.from(folders, folder => FindDescription(folder, folder))));
    const named = await ReadNamedLicenses();
    return Promise.all(Array.from(descriptions, description => ReadPackage(description, named)));
}