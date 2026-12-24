import { dirname } from "node:path";
import { CrateAddress } from "./CrateAddress.ts";
import type { ILibrary } from "./ILibrary.ts";
import { JsonValue } from "./JsonValue.ts";
import { ReadLicenseFiles } from "./LicenseFiles.ts";
import { OwnLicense } from "./OwnLicense.ts";
import { OutputOf } from "./ProgramOutput.ts";

/** What Cargo says about a crate. */
interface ICrate {
    /** The name of the crate. */
    readonly Name: string;

    /** The version of the crate. */
    readonly Version: string;

    /** The license, or null when the crate only holds a file with one. */
    readonly License: string | null;

    /** The authors of the crate. */
    readonly Authors: readonly string[];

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

/** The crates in what cargo metadata prints: those of the project and the project itself. */
export function DescribedCrates(metadata: string): readonly ICrate[] {
    return JsonValue.Parse("The output of cargo metadata", metadata).Field("packages").Items().map(crate => {
        const license = crate.Field("license");
        return {
            Name: crate.Field("name").Text(),
            Version: crate.Field("version").Text(),
            License: license.IsNull() ? null : license.Text(),
            Authors: crate.Field("authors").Items().map(author => author.Text()),
            Manifest: crate.Field("manifest_path").Text(),
        };
    });
}

/** The crate with its license files. */
async function ReadCrate(crate: ICrate): Promise<ILibrary> {
    return {
        Title: `${crate.Name} ${crate.Version}`,
        License: crate.License ?? OwnLicense,
        Copyright: crate.Authors.length === 0 ? "" : `Copyright ${crate.Authors.join(", ")}`,
        Source: CrateAddress(crate.Name, crate.Version),
        Files: await ReadLicenseFiles(dirname(crate.Manifest)),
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