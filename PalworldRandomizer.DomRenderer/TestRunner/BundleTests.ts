import { readdirSync, readFileSync, statSync } from "node:fs";
import Path from "node:path";
import { pathToFileURL } from "node:url";
import { build, type BuildOptions, type Plugin } from "esbuild";
import { YamlFiles } from "../Bundling/YamlFiles.ts";
import type { ITestBundle } from "./ITestBundle.ts";

/** The folder of the runner. */
const _folder = import.meta.dirname;

/** The folder of the renderer. */
const _renderer = Path.dirname(_folder);

/** The folders whose test files are not of the app: the packages, and the lint rules, whose tests run by themselves. */
const _otherFolders: readonly string[] = ["node_modules", "Lint"];

/** The name of a test file. */
const _testFile = /\.test\.tsx?$/;

/** The module with the assertions of Node.js, and the namespace in the bundler of the one that the tests get. */
const _assertions = "node:assert/strict";

/** The paths of the test files, first those without a page, and the largest first, because they take the longest. */
function FindTestFiles(): readonly string[] {
    const files = readdirSync(_renderer, { withFileTypes: true }).filter(entry => !_otherFolders.includes(entry.name))
        .flatMap(entry => entry.isDirectory()
            ? readdirSync(Path.join(_renderer, entry.name), { recursive: true, encoding: "utf8" })
                .map(file => `${entry.name}/${file.replaceAll(Path.sep, "/")}`)
            : [entry.name])
        .filter(file => _testFile.test(file));
    const bySize = files.map(file => ({ File: file, Size: statSync(Path.join(_renderer, file)).size }))
        .sort((first, second) => second.Size - first.Size).map(({ File: file }) => file);
    return [...bySize.filter(file => file.endsWith(".ts")), ...bySize.filter(file => file.endsWith(".tsx"))];
}

/** The plugin that gives the tests readable assertions, and each module the address that it has outside the bundle. */
function TestModules(): Plugin {
    return {
        name: "test-modules",

        /**
         * Has the bundler give the assertions of Node.js themselves only to the runner, and put the address of each
         * module in the place of import.meta.url.
         */
        setup(bundler) {
            bundler.onResolve({ filter: new RegExp(`^${_assertions}$`) }, ({ importer, namespace, path }) =>
                namespace === _assertions || Path.dirname(importer) === _folder
                    ? { external: true } : { path, namespace: _assertions });
            bundler.onLoad({ filter: /./, namespace: _assertions }, () => ({
                contents: `import Assert from "${_assertions}";
                    import { ReadableAssertions } from "./ReadableAssertions.ts";
                    export default ReadableAssertions(Assert);`,
                resolveDir: _folder,
            }));
            bundler.onLoad({ filter: /\.tsx?$/ }, ({ path }) => ({
                contents: readFileSync(path, "utf8")
                    .replaceAll("import.meta.url", JSON.stringify(pathToFileURL(path).href)),
                loader: path.endsWith(".tsx") ? "tsx" : "ts",
            }));
        },
    };
}

/** The module that runs each test file on demand. */
function EntryModule(files: readonly string[]): string {
    const loaders = files.map(file => `${JSON.stringify(file)}: () => import(${JSON.stringify(`./${file}`)})`);
    return `import { RunTestFiles } from "./TestRunner/RunTestFiles.ts";
        export const RunAll = messages => RunTestFiles({ ${loaders.join(", ")} }, messages);`;
}

/**
 * Bundles all test files, or the one that is given, with the modules that they test, so that a process loads each
 * module once. jsdom stays outside, because it reads files beside its own.
 */
export async function BundleTests(testFile?: string): Promise<ITestBundle> {
    const files = FindTestFiles().filter(file => testFile === undefined || file === testFile);
    const bundle = Path.join(_renderer, "node_modules/.cache/Tests.mjs");
    const options: BuildOptions = {
        stdin: { contents: EntryModule(files), resolveDir: _renderer, loader: "js" },
        outfile: bundle, bundle: true, platform: "node", format: "esm", logLevel: "warning",
        absWorkingDir: _renderer, jsx: "automatic", sourcemap: "external", external: ["jsdom", "global-jsdom"],
        define: { "process.env.NODE_ENV": JSON.stringify("development") }, plugins: [YamlFiles(), TestModules()],
        // The packages that are CommonJS modules call require for the modules of Node.js.
        banner: {
            js: "import { createRequire as MakeRequire } from 'node:module';"
                + "const require = MakeRequire(import.meta.url);",
        },
    };
    await build(options);
    return { Path: bundle, Files: files };
}