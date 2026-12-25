import { dirname } from "node:path";
import { CrateAddress } from "./CrateAddress.ts";
import type { ILibrary } from "./ILibrary.ts";
import { JsonValue } from "./JsonValue.ts";
import { ReadLicenseFiles } from "./LicenseFiles.ts";
import { OwnLicense } from "./OwnLicense.ts";
import { OutputOf } from "./ProgramOutput.ts";

/** The holders of the copyright of crates that name no author, by the address of the repository of the crates. */
const _holders: ReadonlyMap<string, string> = new Map([
    ["https://github.com/madsmtm/objc2", "Mads Marquart"],
    ["https://github.com/wravery/webview2-rs", "(c) 2021 Bill Avery"],
]);

/**
 * The folder of each of these crates that holds a license of others but no code that the app compiles, by the name of
 * the crate: a copy of D-Bus, for which the app takes the library of the system, the dialogs for Linux, where the app
 * goes without that crate, and locks for programs without the standard library.
 */
const _uncompiled: ReadonlyMap<string, string> = new Map([
    ["libdbus-sys", "vendor"],
    ["rfd", "src/backend/xdg_desktop_portal"],
    ["tracing-core", "src/spin"],
]);

/** What Cargo says about a crate. */
interface ICrate {
    /** The name of the crate. */
    readonly Name: string;

    /** The version of the crate. */
    readonly Version: string;

    /** The license, or null when the crate only holds a file with one. */
    readonly License: string | null;

    /** Who holds the copyright, or an empty text. */
    readonly Copyright: string;

    /** The path of the file Cargo.toml of the crate. */
    readonly Manifest: string;
}

/**
 * The crates that Cargo links into the program for the target, each as its name and version. The program itself comes
 * first in Cargo's list and is left out, and so are the crates that only run while it compiles.
 */
function LinkedCrates(folder: string, target: string): ReadonlySet<string> {
    const tree = OutputOf("cargo", folder, ["tree", "--locked", "--target", target, "--edges", "normal,no-proc-macro",
        "--prefix", "none", "--format", "{p}"]);
    return new Set(tree.trim().split("\n").slice(1).map(line => line.trim().split(" ").slice(0, 2).join(" ")));
}

/** The copyright of the crate that cargo metadata describes: its authors, or else the holder for its repository. */
function CopyrightOf(crate: JsonValue): string {
    const authors = crate.Field("authors").Items().map(author => author.Text()).join(", ");
    const repository = crate.Field("repository");
    const holder = authors || (repository.IsNull() ? "" : _holders.get(repository.Text()) ?? "");
    return holder === "" ? "" : `Copyright ${holder}`;
}

/** The crates in what cargo metadata prints: those of the project and the project itself. */
export function DescribedCrates(metadata: string): readonly ICrate[] {
    return JsonValue.Parse("The output of cargo metadata", metadata).Field("packages").Items().map(crate => {
        const license = crate.Field("license");
        return {
            Name: crate.Field("name").Text(),
            Version: crate.Field("version").Text(),
            License: license.IsNull() ? null : license.Text(),
            Copyright: CopyrightOf(crate),
            Manifest: crate.Field("manifest_path").Text(),
        };
    });
}

/** The crate with its license files. */
async function ReadCrate(crate: ICrate): Promise<ILibrary> {
    return {
        Title: `${crate.Name} ${crate.Version}`,
        License: crate.License ?? OwnLicense,
        Copyright: crate.Copyright,
        Source: CrateAddress(crate.Name, crate.Version),
        Files: await ReadLicenseFiles(dirname(crate.Manifest), _uncompiled.get(crate.Name)),
    };
}

/** The crates in the program that the file Cargo.toml describes, built for the target. */
export async function ReadCrates(manifest: string, target: string): Promise<readonly ILibrary[]> {
    const folder = dirname(manifest);
    const linked = LinkedCrates(folder, target);
    const metadata = OutputOf("cargo", folder,
        ["metadata", "--locked", "--format-version", "1", "--filter-platform", target]);
    const crates = DescribedCrates(metadata).filter(crate => linked.has(`${crate.Name} v${crate.Version}`));

    if (crates.length === 0 || crates.length !== linked.size) {
        throw new Error(`Cargo links ${String(linked.size)} crates and describes ${String(crates.length)} of them.`);
    }

    return Promise.all(crates.map(ReadCrate));
}