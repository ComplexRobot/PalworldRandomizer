import { readdir, readFile, writeFile } from "node:fs/promises";
import { basename, extname, join, resolve } from "node:path";
import { parseArgs, type ParseArgsConfig } from "node:util";
import { build, type BuildOptions, type Plugin, type PluginBuild } from "esbuild";
import { parse } from "yaml";

/** The ending of the names of the language files. */
const _languageFileEnding = ".yml";

/** The namespace of the folder of the language files in the bundler, whose own loader reads no folder. */
const _folderNamespace = "language-folder";

/** What each language file of the folder holds, by the name of the file without its ending. */
async function ReadFolder(folder: string): Promise<Readonly<Record<string, unknown>>> {
    const files = (await readdir(folder)).filter(file => extname(file) === _languageFileEnding).sort();
    return Object.fromEntries(await Promise.all(files.map(async file =>
        [basename(file, _languageFileEnding), parse(await readFile(join(folder, file), "utf8"))] as const)));
}

/** Has the bundler make a module of the folder of the language files, which holds the texts by language. */
function LoadFolder(bundler: PluginBuild): void {
    bundler.onResolve({ filter: /\/Metadata\/Locales$/ }, folder => ({
        path: resolve(folder.resolveDir, folder.path),
        namespace: _folderNamespace,
    }));
    bundler.onLoad({ filter: /./, namespace: _folderNamespace }, async folder => ({
        contents: JSON.stringify(await ReadFolder(folder.path)),
        loader: "json",
    }));
}

/** The plugin that makes a module of each language file, whose default export holds the texts by their names. */
function LanguageFiles(): Plugin {
    return {
        name: "language-files",

        /** Has the bundler load each language file as JSON. */
        setup(bundler) {
            LoadFolder(bundler);
            bundler.onLoad({ filter: /\.yml$/ }, async file => ({
                contents: JSON.stringify(parse(await readFile(file.path, "utf8"))),
                loader: "json",
            }));
        },
    };
}

/** The options for the scripts and style sheets that a page loads. */
function PageOptions(): BuildOptions {
    return { target: "es2024", minify: true };
}

/** The options for the tests, modules that Node.js runs and that take each package from node_modules. */
function TestOptions(): BuildOptions {
    return { platform: "node", packages: "external", sourcemap: "inline", outExtension: { ".js": ".mjs" } };
}

/**
 * Bundles each file that the arguments name, a path relative to the folder of the renderer, into the folder of the
 * option outdir, under the same path. The option version gives the text that takes the place of the name AppVersion.
 * The option tests bundles test files for Node.js, and the option list names a file for the bundler's list of the
 * modules in each bundle.
 */
async function Bundle(): Promise<void> {
    const config = {
        allowPositionals: true,
        options: {
            outdir: { type: "string" }, version: { type: "string" }, list: { type: "string" },
            tests: { type: "boolean", default: false },
        },
    } as const satisfies ParseArgsConfig;
    const { values, positionals } = parseArgs(config);

    if (values.outdir === undefined || values.version === undefined || positionals.length === 0) {
        throw new Error("Usage: node --import jiti/register Bundling/Bundle.ts [--tests] [--list <file>] "
            + "--version <version> --outdir <folder> <file>...");
    }

    const options: BuildOptions = {
        entryPoints: positionals, outdir: values.outdir, outbase: ".", bundle: true, format: "esm", logLevel: "warning",
        metafile: true, plugins: [LanguageFiles()], define: { AppVersion: JSON.stringify(values.version) },
        ...values.tests ? TestOptions() : PageOptions(),
    };
    const { metafile } = await build(options);

    if (values.list !== undefined) {
        await writeFile(values.list, JSON.stringify(metafile));
    }
}

await Bundle();