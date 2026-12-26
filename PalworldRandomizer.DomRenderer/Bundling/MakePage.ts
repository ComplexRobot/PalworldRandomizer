import { readFile, writeFile } from "node:fs/promises";
import { build, type BuildOptions } from "esbuild";
import { ScriptTarget } from "./ScriptTarget.ts";

/** The tag of the page after which the script goes, before every tag that loads a file. */
const _tagBefore = "<meta charset=\"UTF-8\">";

/**
 * Writes the page that the first argument names to the path of the third one. Puts the script of the module that the
 * second one names into it, as one expression, which leaves no name in the page.
 */
async function MakePage(): Promise<void> {
    const [pagePath = "", modulePath = "", outputPath = ""] = process.argv.slice(2);
    const page = await readFile(pagePath, "utf8");
    const options: BuildOptions = {
        entryPoints: [modulePath], bundle: true, format: "iife", target: ScriptTarget, minify: true, write: false,
    };
    const { outputFiles = [] } = await build(options);
    const script = outputFiles.map(file => file.text.trim()).join("");

    if (!page.includes(_tagBefore)) {
        throw new Error(`${pagePath} does not hold ${_tagBefore}.`);
    }

    await writeFile(outputPath, page.replace(_tagBefore, tag => `${tag}\n    <script>${script}</script>`));
}

await MakePage();