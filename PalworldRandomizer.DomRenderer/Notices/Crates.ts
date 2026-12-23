import { execFileSync } from "node:child_process";
import { dirname } from "node:path";
import type { ILibrary } from "./ILibrary.ts";
import { ReadLicenseFiles } from "./LicenseFiles.ts";

/** What Cargo says about a crate. */
declare interface ICratePackage {
    /** The name of the crate. */
    readonly name: string;

    /** The version of the crate. */
    readonly version: string;

    /** The license, or null when the crate only holds a file with one. */
    readonly license: string | null;

    /** The authors of the crate. */
    readonly authors: readonly string[];

    /** The path of the file Cargo.toml of the crate. */
    readonly manifest_path: string;
}

/** What Cargo says about a project. */
declare interface ICargoMetadata {
    /** The crates of the project and the project itself. */
    readonly packages: readonly ICratePackage[];
}

/** The most bytes that a program may print. */
const _mostOutput = 256 * 1024 * 1024;

/** What the program prints when it runs in the folder. */
export function OutputOf(program: string, folder: string, options: readonly string[]): string {
    return execFileSync(program, options, { cwd: folder, encoding: "utf8", maxBuffer: _mostOutput });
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

/** The crate with its license files. */
async function ReadCrate(crate: ICratePackage): Promise<ILibrary> {
    return {
        Title: `${crate.name} ${crate.version}`,
        License: crate.license ?? "a license of its own",
        Copyright: crate.authors.length === 0 ? "" : `Copyright ${crate.authors.join(", ")}`,
        Source: `https://crates.io/crates/${crate.name}/${crate.version}`,
        Files: await ReadLicenseFiles(dirname(crate.manifest_path)),
    };
}

/** The crates in the program that the file Cargo.toml describes, built for the target. */
export async function ReadCrates(manifest: string, target: string): Promise<readonly ILibrary[]> {
    const folder = dirname(manifest);
    const linked = LinkedCrates(folder, target);
    const metadata = JSON.parse(OutputOf("cargo", folder,
        ["metadata", "--locked", "--format-version", "1", "--filter-platform", target])) as ICargoMetadata;
    const crates = metadata.packages.filter(crate => linked.has(`${crate.name} v${crate.version}`));

    if (crates.length === 0 || crates.length !== linked.size) {
        throw new Error(`Cargo links ${String(linked.size)} crates and describes ${String(crates.length)} of them.`);
    }

    return Promise.all(crates.map(ReadCrate));
}