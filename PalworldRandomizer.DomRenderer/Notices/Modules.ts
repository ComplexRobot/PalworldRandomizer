import { join } from "node:path";
import type { Metafile } from "esbuild";
import type { ILibrary } from "./ILibrary.ts";
import { ReadLicenseFiles, ReadText } from "./LicenseFiles.ts";

/** What the file package.json of a package says. */
declare interface IModulePackage {
    /** The name of the package. */
    readonly name: string;

    /** The version of the package. */
    readonly version: string;

    /** The license, as an SPDX expression. */
    readonly license?: string;

    /** The author of the package. */
    readonly author?: string | { readonly name: string };
}

/** The folder of the package from which a file comes. */
const _packageFolder = /^.*node_modules\/(?:@[^/]+\/)?[^/]+/;

/** The package in the folder. */
async function ReadModule(folder: string): Promise<ILibrary> {
    const description = await ReadText(join(folder, "package.json"));
    const { name, version, license, author } = JSON.parse(description) as IModulePackage;
    const holder = typeof author === "object" ? author.name : author;
    return {
        Title: `${name} ${version}`,
        License: license ?? "a license of its own",
        Copyright: holder === undefined ? "" : `Copyright ${holder}`,
        Source: `https://www.npmjs.com/package/${name}/v/${version}`,
        Files: await ReadLicenseFiles(folder),
    };
}

/** The npm packages with code in the scripts that the bundler made, as its lists of them say. */
export async function ReadModules(lists: readonly string[]): Promise<readonly ILibrary[]> {
    const bundles = await Promise.all(lists.map(async list => JSON.parse(await ReadText(list)) as Metafile));
    const folders = bundles.flatMap(bundle => Object.values(bundle.outputs))
        .flatMap(script => Object.entries(script.inputs))
        .filter(([, part]) => part.bytesInOutput > 0)
        .flatMap(([path]) => _packageFolder.exec(path) ?? []);
    return Promise.all(Array.from(new Set(folders), ReadModule));
}