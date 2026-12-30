import { readdir, readFile } from "node:fs/promises";
import { basename, extname, join, resolve } from "node:path";
import type { OnLoadResult, Plugin, PluginBuild } from "esbuild";
import { parse } from "yaml";

/** The ending of the names of the language files. */
const _languageFileEnding = ".yml";

/** The namespace of the folder of the language files in the bundler, whose own loader reads no folder. */
const _folderNamespace = "language-folder";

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
export function YamlFiles(): Plugin {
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