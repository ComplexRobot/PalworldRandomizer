import { join } from "node:path";
import type { ILibrary } from "./ILibrary.ts";
import { JsonValue } from "./JsonValue.ts";
import { ReadLicenseFiles, ReadText } from "./LicenseFiles.ts";
import { OwnLicense } from "./OwnLicense.ts";

/** The folder of the package from which a file comes. */
const _packageFolder = /^.*node_modules\/(?:@[^/]+\/)?[^/]+/;

/** The JSON text of the file at the path. */
async function ReadJson(path: string): Promise<JsonValue> {
    return JsonValue.Parse(path, await ReadText(path));
}

/** The name of the author in the file package.json, which gives it as a text or as an object with details. */
function AuthorName(author: JsonValue): string {
    return author.IsText() ? author.Text() : author.Field("name").Text();
}

/** The package in the folder. */
async function ReadModule(folder: string): Promise<ILibrary> {
    const description = await ReadJson(join(folder, "package.json"));
    const name = description.Field("name").Text();
    const version = description.Field("version").Text();
    const author = description.OptionalField("author");
    return {
        Title: `${name} ${version}`,
        License: description.OptionalField("license")?.Text() ?? OwnLicense,
        Copyright: author === null ? "" : `Copyright ${AuthorName(author)}`,
        Source: `https://www.npmjs.com/package/${name}/v/${version}`,
        Files: await ReadLicenseFiles(folder),
    };
}

/** The npm packages with code in the scripts that the bundler made, as its lists of them say. */
export async function ReadModules(lists: readonly string[]): Promise<readonly ILibrary[]> {
    const bundles = await Promise.all(lists.map(ReadJson));
    const folders = bundles.flatMap(bundle => [...bundle.Field("outputs").Fields().values()])
        .flatMap(script => [...script.Field("inputs").Fields()])
        .filter(([, part]) => part.Field("bytesInOutput").Count() > 0)
        .flatMap(([path]) => _packageFolder.exec(path) ?? []);
    return Promise.all(Array.from(new Set(folders), ReadModule));
}