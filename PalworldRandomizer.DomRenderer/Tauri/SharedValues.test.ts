import Assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { DotNetVersion } from "./DotNetVersion.ts";

/** The address of the folder of the repo. */
const _repo = new URL("../../", import.meta.url).href;

/** Each other place that holds the name of the app, as a file and the text that stands around the name in it. */
const _nameHolders: readonly (readonly [string, RegExp])[] = [
    ["PalworldRandomizer.Core/Metadata/Locales/en.yml", /^WindowTitle: (.+)$/m],
    ["PalworldRandomizer.DomRenderer/Page/index.html", /<title>(.+)<\/title>/],
    ["PalworldRandomizer.DomRenderer/Page/index.html", /<h2>(.+)<\/h2>/],
    ["PalworldRandomizer.DomRenderer/Tauri/EditMenu.ts", /text: "(.+)", items: \[\{ item: "Hide" \}/],
    ["PalworldRandomizer.Tauri/src/IQuestion.rs", /_title: &str = "(.+)";/],
    ["PalworldRandomizer.Tauri/tauri.conf.json", /"title": "(.+)"/],
];

/** What stands in the file of the repo where the pattern has its group. */
async function ValueIn(file: string, pattern: RegExp): Promise<string | undefined> {
    return pattern.exec(await readFile(new URL(file, _repo), "utf8"))?.[1];
}

await test("the page installs the version of .NET for which the app's program is built", async () => {
    const project = "PalworldRandomizer.AppProcess/PalworldRandomizer.AppProcess.csproj";
    Assert.equal(await ValueIn(project, /<TargetFramework>net(.+)<\/TargetFramework>/), DotNetVersion);
});

await test("each place that names the app has the name of its product", async () => {
    const name = await ValueIn("PalworldRandomizer.Tauri/tauri.conf.json", /"productName": "(.+)"/);
    Assert.ok(name);

    for (const [file, pattern] of _nameHolders) {
        Assert.equal(await ValueIn(file, pattern), name, file);
    }
});