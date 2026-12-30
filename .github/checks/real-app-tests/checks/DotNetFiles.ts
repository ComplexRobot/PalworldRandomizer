import { createHash } from "node:crypto";
import { copyFileSync, cpSync, existsSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import Path from "node:path";
import { DotNetVersion } from "../../../../PalworldRandomizer.DomRenderer/Tauri/DotNetVersion.ts";
import type { UserData } from "../driver/UserData.ts";

/** The folders of the .NET that the computer has, by the names that Node.js gives the systems. */
const _computerFolders: ReadonlyMap<string, string> = new Map([["darwin", "/usr/local/share/dotnet"],
    ["linux", "/usr/share/dotnet"], ["win32", "C:\\Program Files\\dotnet"]]);

/** The program that starts .NET programs. */
const _launcher = process.platform === "win32" ? "dotnet.exe" : "dotnet";

/** The folder of the runtimes in one with .NET. */
const _runtimes = Path.join("shared", "Microsoft.NETCore.App");

/** The file that marks a .NET that the app installed completely, with the hash and the path of each file. */
const _mark = "complete.txt";

/** The folder in which the app keeps the .NET that it installs. */
function DotNetFolder(user: UserData): string {
    return Path.join(user.AppFolder, "DotNet", DotNetVersion);
}

/** Copies the newest .NET of the computer into the folder, under the name of the given patch or of its own. */
export function CopyDotNet(folder: string, patch: string | null = null): void {
    const from = process.env.DOTNET_ROOT ?? _computerFolders.get(process.platform) ?? "";
    const newest = readdirSync(Path.join(from, _runtimes)).filter(name => name.startsWith(`${DotNetVersion}.`))
        .toSorted((one, other) => one.localeCompare(other, "en", { numeric: true })).at(-1);

    if (newest === undefined) {
        throw new Error(`The folder ${from} holds no .NET ${DotNetVersion}.`);
    }

    [_runtimes, Path.join("host", "fxr")].forEach(part => {
        cpSync(Path.join(from, part, newest), Path.join(folder, part, patch ?? newest), { recursive: true });
    });
    copyFileSync(Path.join(from, _launcher), Path.join(folder, _launcher));
}

/** Gives the user a .NET as the app installs it, in the folder of the name, and gives the path of the folder. */
export function InstallDotNet(user: UserData, name: string, patch: string | null = null): string {
    const folder = Path.join(DotNetFolder(user), name);
    CopyDotNet(folder, patch);
    const list = readdirSync(folder, { recursive: true, withFileTypes: true }).filter(entry => entry.isFile())
        .map(entry => Path.join(entry.parentPath, entry.name)).map(path => {
            const hash = createHash("sha512").update(readFileSync(path)).digest("hex");
            return `${hash} ${Path.relative(folder, path).replaceAll(Path.sep, "/")}`;
        });
    writeFileSync(Path.join(folder, _mark), list.join("\n"));
    return folder;
}

/** The names of the folders in which the user has a complete .NET that the app installed. */
export function InstalledDotNets(user: UserData): readonly string[] {
    const folder = DotNetFolder(user);
    return existsSync(folder) ? readdirSync(folder).filter(name => existsSync(Path.join(folder, name, _mark))) : [];
}

/** The path of the library in the .NET of the folder. */
export function LibraryIn(folder: string, name: string): string {
    const found = readdirSync(Path.join(folder, _runtimes), { recursive: true, encoding: "utf8" })
        .find(path => Path.basename(path) === name);

    if (found === undefined) {
        throw new Error(`The .NET in ${folder} has no ${name}.`);
    }

    return Path.join(folder, _runtimes, found);
}