import { readFile } from "node:fs/promises";
import { parseArgs, type ParseArgsConfig } from "node:util";
import { build, type BuildOptions, type Plugin } from "esbuild";
import { parse } from "yaml";

/** The plugin that makes a module of each language file, whose default export holds the texts by their names. */
function LanguageFiles(): Plugin {
    return {
        name: "language-files",

        /** Has the bundler load each language file as JSON. */
        setup(bundler) {
            bundler.onLoad({ filter: /\.yml$/ }, async file => ({
                contents: JSON.stringify(parse(await readFile(file.path, "utf8"))),
                loader: "json",
            }));
        },
    };
}

/** The options for the scripts and style sheets that a page loads. A host's script loads AppPage.js itself. */
function PageOptions(): BuildOptions {
    return { target: "es2024", minify: true, external: ["*/AppPage.js"] };
}

/** The options for the tests, modules that Node.js runs and that take each package from node_modules. */
function TestOptions(): BuildOptions {
    return { platform: "node", packages: "external", sourcemap: "inline", outExtension: { ".js": ".mjs" } };
}

/**
 * Bundles each file that the arguments name, a path relative to the folder of the renderer, into the folder of the
 * option outdir, under the same path. The option version gives the text that takes the place of the name AppVersion.
 * The option tests bundles test files for Node.js.
 */
async function Bundle(): Promise<void> {
    const config = {
        allowPositionals: true,
        options: {
            outdir: { type: "string" }, version: { type: "string" }, tests: { type: "boolean", default: false },
        },
    } as const satisfies ParseArgsConfig;
    const { values, positionals } = parseArgs(config);

    if (values.outdir === undefined || values.version === undefined || positionals.length === 0) {
        throw new Error("Usage: node --import jiti/register Bundling/Bundle.ts [--tests] --version <version> "
            + "--outdir <folder> <file>...");
    }

    const options: BuildOptions = {
        entryPoints: positionals, outdir: values.outdir, outbase: ".", bundle: true, format: "esm", logLevel: "warning",
        plugins: [LanguageFiles()], define: { AppVersion: JSON.stringify(values.version) },
        ...values.tests ? TestOptions() : PageOptions(),
    };
    await build(options);
}

await Bundle();