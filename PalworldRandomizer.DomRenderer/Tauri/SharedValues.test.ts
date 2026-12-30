import Assert from "node:assert/strict";
import { readdir, readFile } from "node:fs/promises";
import { extname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { DotNetVersion } from "./DotNetVersion.ts";

/** The address of the folder of the repo. */
const _repo = new URL("../../", import.meta.url).href;

/** A place that holds a value: a file of the repo, and the text that stands around the value in it. */
type Holder = readonly [string, RegExp];

/** Each place that holds the name of the app alone, beside that of the product. */
const _nameHolders: readonly Holder[] = [
    ["PalworldRandomizer.Core/Metadata/Locales/en.yml", /^WindowTitle: (.+)$/m],
    ["PalworldRandomizer.DomRenderer/Page/index.html", /<title>(.+)<\/title>/],
    ["PalworldRandomizer.DomRenderer/Page/index.html", /<h2>(.+)<\/h2>/],
    ["PalworldRandomizer.Desktop/IQuestion.rs", /_title: &str = "(.+)";/],
    ["PalworldRandomizer.Desktop/tauri.conf.json", /"title": "(.+)"/],
];

/** The file in which the page holds the name of the folder with the icons, and the text around the name. */
const _iconFiles = "PalworldRandomizer.DomRenderer/Tauri/IconFiles.ts";
const _iconFolder = /_folder = "(.+)";/;

/** Each value that two languages share, by what it is, with the two places that hold it. */
const _sharedValues: readonly (readonly [string, Holder, Holder])[] = [
    ["the width of the edges that resize the window on Linux",
        ["PalworldRandomizer.Desktop/Linux/GtkEdges.rs", /_edgeWidth: f64 = (\d+)\.0;/],
        ["PalworldRandomizer.DomRenderer/UI/Window/WindowControls.css", /--window-edge-width: calc\((\d+)px /]],
    ["the folder with the files of the page",
        ["PalworldRandomizer.Desktop/tauri.conf.json", /"frontendDist": "\.\.\/\.build\/Release\/(.+)"/],
        ["PalworldRandomizer.Desktop/build.rs", /cargo:rerun-if-changed=\.\.\/\.build\/\{configuration\}\/(.+)"/]],
    ["the event with which the host asks the page",
        ["PalworldRandomizer.Desktop/WatchedPage.rs", /_question: &str = "(.+)";/],
        ["PalworldRandomizer.DomRenderer/Tauri/HostWatch.ts", /_question = "(.+)";/]],
    ["the event with which the page answers",
        ["PalworldRandomizer.Desktop/WatchedPage.rs", /_answer: &str = "(.+)";/],
        ["PalworldRandomizer.DomRenderer/Tauri/HostWatch.ts", /_answer = "(.+)";/]],
    ["the name under which the page starts the app's program",
        ["PalworldRandomizer.DomRenderer/Tauri/StartProgram.ts", /_program = "(.+)";/],
        ["PalworldRandomizer.Desktop/PalworldRandomizer.Desktop.csproj", /\{"name":"(.+?)","cmd"/]],
    ["the folder of the program among the files of the page and in the data folder",
        ["PalworldRandomizer.Desktop/ProgramFile.rs", /_programFolder: &str = "(.+)";/],
        ["PalworldRandomizer.Desktop/PalworldRandomizer.Desktop.csproj", /<ProgramPath>(.+?)\//]],
    ["the variable that names each .NET that the app installed",
        ["PalworldRandomizer.DomRenderer/Tauri/StartProgram.ts", /_installedDotNets = "(.+)";/],
        ["PalworldRandomizer.Desktop/Program.cs", /_installedDotNets = "(.+)";/]],
    ["the folder of the icons in the data folder", [_iconFiles, _iconFolder],
        ["PalworldRandomizer.Core/Serializer/UAssetData.cs", /ImagesPath\(.+Combine\("(.+?)"/]],
    ["the folder of the icons that the page may read", [_iconFiles, _iconFolder],
        ["PalworldRandomizer.Desktop/capabilities/Icons.json", /"\$APPLOCALDATA\/(.+?)\//]],
];

/** The folders with the files of the app that hold texts for the user. */
const _shippedFolders: readonly string[] = [
    "PalworldRandomizer.Core/Metadata/Locales",
    "PalworldRandomizer.Desktop",
    "PalworldRandomizer.DomRenderer/Browser",
    "PalworldRandomizer.DomRenderer/Page",
    "PalworldRandomizer.DomRenderer/Renderer",
    "PalworldRandomizer.DomRenderer/Tauri",
    "PalworldRandomizer.DomRenderer/UI",
];

/** The endings of the names of those files. */
const _shippedEndings: readonly string[] = [".cs", ".html", ".rs", ".ts", ".tsx", ".yml"];

/** What the name of a test file holds. */
const _testMark = ".test.";

/**
 * Each name of the app that the shipped files in the folder of the repo write, after the name of its file. A name that
 * the app no longer has counts too, since it starts with the name of the game as well.
 */
async function NamesIn(folder: string): Promise<readonly (readonly [string, string])[]> {
    const path = fileURLToPath(new URL(folder, _repo));
    const files = (await readdir(path, { recursive: true }))
        .filter(file => _shippedEndings.includes(extname(file)) && !file.includes(_testMark));
    const names = await Promise.all(files.map(async file => {
        const text = await readFile(join(path, file), "utf8");
        return text.match(/\bPalworld [A-Z]\w*/g)?.map(name => [file, name] as const) ?? [];
    }));
    return names.flat();
}

/** What stands in the file of the repo where the pattern has its group. */
async function ValueIn([file, pattern]: Holder): Promise<string | undefined> {
    return pattern.exec(await readFile(new URL(file, _repo), "utf8"))?.[1];
}

await test("the page installs the version of .NET for which the app's program is built", async () => {
    const version = await ValueIn(["Directory.Build.props", /<TargetFramework>net(.+)<\/TargetFramework>/]);
    Assert.equal(version, DotNetVersion);
});

await test("each place that names the app, alone or in a sentence, has the name of its product", async () => {
    const name = await ValueIn(["PalworldRandomizer.Desktop/tauri.conf.json", /"productName": "(.+)"/]);
    Assert.ok(name);

    for (const holder of _nameHolders) {
        Assert.equal(await ValueIn(holder), name, holder[0]);
    }

    const written = (await Promise.all(_shippedFolders.map(NamesIn))).flat();
    Assert.ok(written.length > 0);
    Assert.deepEqual(written.filter(([, text]) => text !== name), []);
});

await test("each value that two languages share is the same in both", async () => {
    for (const [value, first, second] of _sharedValues) {
        const expected = await ValueIn(first);
        Assert.ok(expected, value);
        Assert.equal(await ValueIn(second), expected, value);
    }
});