// Usage: node BuildPage.ts <folder>
// Makes the page of the interface tests in the folder: the page, the scripts, the styles, the fonts and the pictures of
// the app as its build makes them, with a script of the tests in the place of the host.
import { execFileSync } from "node:child_process";
import { cp, mkdir, readdir, readFile, rename, rm, writeFile } from "node:fs/promises";
import { join, resolve } from "node:path";
import { LoadPackage } from "../host-questions/LoadPackage.ts";
import { RendererFolder } from "../host-questions/Paths.ts";
import { IsObject } from "../made-up-host/IsObject.ts";
import { HasCode } from "../real-app-tests/driver/HasCode.ts";

/** The folder of the texts of the app. */
const _texts = join(RendererFolder, "../PalworldRandomizer.Core/Metadata/Locales");

/** The script of the tests, which takes the place of the host, by its path from the folder of the renderer. */
const _script = "../.github/checks/interface-tests/page/Host.ts";

/** The file of a made-up German, since the app has its texts in English alone. */
const _madeUpTexts = join(_texts, "de.yml");

/** The number of letters after which a made-up text gets one more word. */
const _lettersForWord = 14;

/**
 * Writes texts that are longer than the English ones and stand in brackets, so that a text of another source shows.
 * Fails when the file is there already, because the build deletes it afterwards, and it can be a real one of the app.
 */
async function WriteMadeUpTexts(): Promise<void> {
    const texts: unknown = LoadPackage("yaml").parse(await readFile(join(_texts, "en.yml"), "utf8"));

    if (!IsObject(texts)) {
        throw new TypeError("The file of the English texts holds none.");
    }

    const longer = Object.fromEntries(Object.entries(texts).map(([name, value]) => {
        const text = String(value);
        return [name, `[${text}${" \u00E4\u00F6\u00FC".repeat(Math.ceil(text.length / _lettersForWord))}]`] as const;
    }));

    try {
        await writeFile(_madeUpTexts, JSON.stringify(longer), { flag: "wx" });
    } catch (error) {
        if (!HasCode(error, "EEXIST")) {
            throw error;
        }

        throw new Error(`${_madeUpTexts} exists already, and this build would delete it. `
            + "Delete it if a killed build left it behind. "
            + "A real German file of the app needs another name for the made-up one.", { cause: error });
    }
}

/** Bundles the files into the folder as the build of the app does. */
function Bundle(folder: string, ...files: readonly string[]): void {
    execFileSync(process.execPath, ["Bundling/Bundle.ts", "--outdir", folder, ...files],
        { cwd: RendererFolder, stdio: "inherit" });
}

/** The weights of the font of the texts, which the project file of the renderer names for the app. */
async function ReadWeights(): Promise<readonly string[]> {
    const project = await readFile(join(RendererFolder, "PalworldRandomizer.DomRenderer.csproj"), "utf8");
    const [, weights] = /<InterWeight Include="([^"]+)"/.exec(project) ?? [];

    if (weights === undefined) {
        throw new Error("The project file of the renderer names no weights of the font of the texts.");
    }

    return weights.split(";");
}

/** Copies the fonts and the pictures of the app. */
async function CopyAssets(assets: string): Promise<void> {
    await Promise.all(["Fonts", "Pictures"].map(folder =>
        cp(join(RendererFolder, folder), join(assets, folder), { recursive: true })));
    const source = join(RendererFolder, "node_modules/@fontsource/inter");
    const target = join(assets, "Fonts/Inter");
    const weights = await ReadWeights();
    const files = (await readdir(join(source, "files")))
        .filter(file => weights.some(weight => file.endsWith(`-${weight}-normal.woff2`)));
    await Promise.all([...weights.map(weight => `${weight}.css`), ...files.map(file => join("files", file))]
        .map(file => cp(join(source, file), join(target, file))));
}

/** Makes the page in the folder. */
async function BuildPage(folder: string): Promise<void> {
    const [assets, scripts] = [join(folder, "Assets"), join(folder, "scripts")];
    await rm(folder, { recursive: true, force: true });
    await mkdir(assets, { recursive: true });
    await WriteMadeUpTexts();

    try {
        Bundle(assets, "UI/StartUI.tsx", "UI/UI.css");
        Bundle(scripts, _script);
    } finally {
        await rm(_madeUpTexts);
    }

    // The bundler writes the folder above its own under another name.
    await rename(join(scripts, _script.replace("..", "_.._").replace(/ts$/, "js")), join(folder, "Host.js"));
    await CopyAssets(assets);
    await cp(join(RendererFolder, "Page/index.html"), join(folder, "index.html"));
    await writeFile(join(assets, "Notices.txt"), "A line of the notices in the test.\n".repeat(200));
}

const [_folder] = process.argv.slice(2);

if (_folder === undefined) {
    throw new Error("Usage: node BuildPage.ts <folder>");
}

await BuildPage(resolve(_folder));