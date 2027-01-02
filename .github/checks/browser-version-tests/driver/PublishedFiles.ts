import { existsSync, readdirSync, readFileSync } from "node:fs";
import Path from "node:path";

/** The files of the published app, each of which the disk gives once for all tests. */
export class PublishedFiles {
    /** The folder with index.html. */
    private readonly _folder: string;

    /** The contents of the files so far by their paths. */
    private readonly _contents = new Map<string, Buffer>();

    /** The names of the assemblies of .NET. */
    public readonly Assemblies: ReadonlySet<string>;

    /** Takes the folder. Fails when the app is not in it. */
    public constructor(folder: string) {
        this._folder = folder;
        this.Assemblies = new Set(readdirSync(Path.join(folder, "_framework"))
            .filter(name => name.endsWith(".wasm") && !name.startsWith("dotnet.")));

        if (!existsSync(Path.join(folder, "index.html")) || this.Assemblies.size === 0) {
            throw new Error(`The folder ${folder} holds no published app.`);
        }
    }

    /** The content of the file at the path in the folder, or null without such a file. */
    public Read(path: string): Buffer | null {
        const present = this._contents.get(path);

        if (present !== undefined) {
            return present;
        }

        const file = Path.join(this._folder, path);

        if (!existsSync(file)) {
            return null;
        }

        const content = readFileSync(file);
        this._contents.set(path, content);
        return content;
    }
}