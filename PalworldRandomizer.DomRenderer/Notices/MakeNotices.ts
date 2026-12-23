import { writeFile } from "node:fs/promises";
import { parseArgs, type ParseArgsConfig } from "node:util";
import { ReadAssets } from "./Assets.ts";
import { ReadCrates } from "./Crates.ts";
import { LibraryNotices } from "./LibraryNotices.ts";
import { ReadModules } from "./Modules.ts";
import { NoticeFile } from "./NoticeFile.ts";
import { ReadPackages } from "./Packages.ts";
import { ReadRustLibrary } from "./RustLibrary.ts";

/**
 * Writes the file of the option out with the licenses and notices of everything of others that an app ships: the npm
 * packages in the lists of the bundler, the NuGet packages and the other files in the lists of the options packages and
 * assets, and, when the options manifest and target name a Rust program and its system, its crates.
 */
async function MakeNotices(): Promise<void> {
    const config = {
        options: {
            out: { type: "string" }, bundles: { type: "string", multiple: true }, packages: { type: "string" },
            assets: { type: "string" }, manifest: { type: "string" }, target: { type: "string" },
        },
    } as const satisfies ParseArgsConfig;
    const { out, bundles, packages, assets, manifest, target } = parseArgs(config).values;

    if (out === undefined || bundles === undefined || packages === undefined || assets === undefined) {
        throw new Error("Usage: node --import jiti/register Notices/MakeNotices.ts --out <file> --bundles <list>... "
            + "--packages <list> --assets <list> [--manifest <Cargo.toml> --target <system>]");
    }

    const crates = manifest === undefined || target === undefined ? []
        : [...await ReadCrates(manifest, target), ...await ReadRustLibrary(target)];
    const libraries = [...await ReadModules(bundles), ...await ReadPackages(packages), ...await ReadAssets(assets),
        ...crates];
    const notices = await Promise.all(libraries.map(LibraryNotices));
    await writeFile(out, NoticeFile(notices.flat()));
}

await MakeNotices();