import { writeFile } from "node:fs/promises";
import { parseArgs, type ParseArgsConfig } from "node:util";
import { build, type BuildOptions } from "esbuild";
import { ScriptTarget } from "./ScriptTarget.ts";
import { YamlFiles } from "./YamlFiles.ts";

/** The modules that the scripts of the browser app load from the published page, by the paths that they name. */
const _publishedModules: readonly string[] = ["./Assets/UI/StartUI.js", "./_framework/dotnet.js"];

/**
 * Bundles each file that the arguments name, a path relative to the folder of the renderer, into the folder of the
 * option outdir, under the same path. The option list names a file for the bundler's list of the modules in each
 * bundle.
 */
async function Bundle(): Promise<void> {
    const config = {
        allowPositionals: true,
        options: { outdir: { type: "string" }, list: { type: "string" } },
    } as const satisfies ParseArgsConfig;
    const { values, positionals } = parseArgs(config);

    if (values.outdir === undefined || positionals.length === 0) {
        throw new Error("Usage: node --import jiti/register Bundling/Bundle.ts [--list <file>] --outdir <folder> "
            + "<file>...");
    }

    const options: BuildOptions = {
        entryPoints: positionals, outdir: values.outdir, outbase: ".", bundle: true, format: "esm", logLevel: "warning",
        metafile: true, plugins: [YamlFiles()], target: ScriptTarget, minify: true, external: [..._publishedModules],
    };
    const { metafile } = await build(options);

    if (values.list !== undefined) {
        await writeFile(values.list, JSON.stringify(metafile));
    }
}

await Bundle();