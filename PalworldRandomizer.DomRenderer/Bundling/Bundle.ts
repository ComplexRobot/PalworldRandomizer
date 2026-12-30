import { writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { parseArgs, type ParseArgsConfig } from "node:util";
import { build, type BuildOptions, type Plugin } from "esbuild";
import { ScriptTarget } from "./ScriptTarget.ts";
import { YamlFiles } from "./YamlFiles.ts";

/** The modules that the scripts of the browser app load from the published page, by the paths that they name. */
const _publishedModules: readonly string[] = ["./Assets/UI/StartUI.js", "./_framework/dotnet.js"];

/** The plugin that takes the file in the place of the module, wherever another module or the arguments name that. */
function ReplacedModule(module: string, file: string): Plugin {
    return {
        name: "replaced-module",

        /** Looks at each module that the bundler finds. */
        setup(bundler) {
            bundler.onResolve({ filter: /./ }, ({ path, resolveDir }) =>
                resolve(resolveDir, path) === resolve(module) ? { path: resolve(file) } : undefined);
        },
    };
}

/**
 * The options for the way in which the bundler finds and reads modules. The replacement names a module and a file, with
 * an equals sign between them. That file lies outside of this folder and still takes its packages from here.
 */
function ModuleOptions(replacement: string | undefined): BuildOptions {
    if (replacement === undefined) {
        return { plugins: [YamlFiles()] };
    }

    const [module, file] = replacement.split("=");

    if (module === undefined || file === undefined) {
        throw new Error(`The option replace has no equals sign between a module and a file: ${replacement}`);
    }

    return { plugins: [ReplacedModule(module, file), YamlFiles()], nodePaths: [resolve("node_modules")] };
}

/**
 * Bundles each file that the arguments name, a path relative to the folder of the renderer, into the folder of the
 * option outdir, under the same path. The option list names a file for the bundler's list of the modules in each
 * bundle. The option replace, of the form module=file, takes a file of the checks in the place of a module.
 */
async function Bundle(): Promise<void> {
    const config = {
        allowPositionals: true,
        options: { outdir: { type: "string" }, list: { type: "string" }, replace: { type: "string" } },
    } as const satisfies ParseArgsConfig;
    const { values, positionals } = parseArgs(config);

    if (values.outdir === undefined || positionals.length === 0) {
        throw new Error("Usage: node --import jiti/register Bundling/Bundle.ts [--list <file>] "
            + "[--replace <module>=<file>] --outdir <folder> <file>...");
    }

    const options: BuildOptions = {
        entryPoints: positionals, outdir: values.outdir, outbase: ".", bundle: true, format: "esm", logLevel: "warning",
        metafile: true, ...ModuleOptions(values.replace), target: ScriptTarget, minify: true,
        external: [..._publishedModules],
    };
    const { metafile } = await build(options);

    if (values.list !== undefined) {
        await writeFile(values.list, JSON.stringify(metafile));
    }
}

await Bundle();