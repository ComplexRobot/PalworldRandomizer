import { readdir, readFile, writeFile } from "node:fs/promises";
import { basename, extname, join, resolve } from "node:path";
import { parseArgs, type ParseArgsConfig } from "node:util";
import { build, type BuildOptions, type OnLoadResult, type Plugin, type PluginBuild } from "esbuild";
import { parse } from "yaml";
import { ScriptTarget } from "./ScriptTarget.ts";

/** The ending of the names of the language files. */
const _languageFileEnding = ".yml";

/** The namespace of the folder of the language files in the bundler, whose own loader reads no folder. */
const _folderNamespace = "language-folder";

/** The modules that the scripts of the browser app load from the published page, by the paths that they name. */
const _publishedModules: readonly string[] = ["./Assets/UI/StartUI.js", "./_framework/dotnet.js"];

/** What the YAML file holds. */
async function ReadYamlFile(path: string): Promise<unknown> {
    return parse(await readFile(path, "utf8"));
}

/** The module whose default export is the content. */
function JsonModule(content: unknown): OnLoadResult {
    return { contents: JSON.stringify(content), loader: "json" };
}

/** What each language file of the folder holds, by the name of the file without its ending. */
async function ReadFolder(folder: string): Promise<Readonly<Record<string, unknown>>> {
    const files = (await readdir(folder)).filter(file => extname(file) === _languageFileEnding).sort();
    return Object.fromEntries(await Promise.all(files.map(async file =>
        [basename(file, _languageFileEnding), await ReadYamlFile(join(folder, file))] as const)));
}

/** Has the bundler make a module of the folder of the language files, which holds the texts by language. */
function LoadFolder(bundler: PluginBuild): void {
    bundler.onResolve({ filter: /\/Metadata\/Locales$/ }, folder => ({
        path: resolve(folder.resolveDir, folder.path),
        namespace: _folderNamespace,
    }));
    bundler.onLoad({ filter: /./, namespace: _folderNamespace },
        async folder => JsonModule(await ReadFolder(folder.path)));
}

/** The plugin that makes a module of each YAML file and of the folder of the language files. */
function YamlFiles(): Plugin {
    return {
        name: "yaml-files",

        /** Has the bundler load each YAML file as JSON. */
        setup(bundler) {
            LoadFolder(bundler);
            bundler.onLoad({ filter: /\.ya?ml$/ },
                async file => JsonModule(await ReadYamlFile(file.path)));
        },
    };
}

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
    const [module, file] = replacement?.split("=") ?? [];
    return module === undefined || file === undefined ? { plugins: [YamlFiles()] }
        : { plugins: [ReplacedModule(module, file), YamlFiles()], nodePaths: [resolve("node_modules")] };
}

/** The options for the scripts and style sheets that a page loads. */
function PageOptions(): BuildOptions {
    return { target: ScriptTarget, minify: true, external: [..._publishedModules] };
}

/** The options for the tests, modules that Node.js runs and that take each package from node_modules. */
function TestOptions(): BuildOptions {
    return { platform: "node", packages: "external", sourcemap: "inline", outExtension: { ".js": ".mjs" } };
}

/**
 * Bundles each file that the arguments name, a path relative to the folder of the renderer, into the folder of the
 * option outdir, under the same path. The option tests bundles test files for Node.js, and the option list names a
 * file for the bundler's list of the modules in each bundle. The option replace, of the form module=file, takes a file
 * of the checks in the place of a module.
 */
async function Bundle(): Promise<void> {
    const config = {
        allowPositionals: true,
        options: {
            outdir: { type: "string" }, list: { type: "string" }, replace: { type: "string" },
            tests: { type: "boolean", default: false },
        },
    } as const satisfies ParseArgsConfig;
    const { values, positionals } = parseArgs(config);

    if (values.outdir === undefined || positionals.length === 0) {
        throw new Error("Usage: node --import jiti/register Bundling/Bundle.ts [--tests] [--list <file>] "
            + "[--replace <module>=<file>] --outdir <folder> <file>...");
    }

    const options: BuildOptions = {
        entryPoints: positionals, outdir: values.outdir, outbase: ".", bundle: true, format: "esm", logLevel: "warning",
        metafile: true, ...ModuleOptions(values.replace), ...values.tests ? TestOptions() : PageOptions(),
    };
    const { metafile } = await build(options);

    if (values.list !== undefined) {
        await writeFile(values.list, JSON.stringify(metafile));
    }
}

await Bundle();