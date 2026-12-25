import Assert from "node:assert/strict";
import { test } from "node:test";
import { mockIPC } from "@tauri-apps/api/mocks";
import { SetEditMenu } from "./EditMenu.ts";

await test("the menus on macOS have the texts of the language", async () => {
    const made: string[] = [];
    // The app's page has a window, which Node.js lacks.
    Object.defineProperty(globalThis, "window", { value: globalThis });
    mockIPC((command, options) => {
        made.push(`${command} ${JSON.stringify(options)}`);
        return [1, "menu"];
    });
    await SetEditMenu({ WindowTitle: "App", EditMenuName: "Bearbeiten" });
    Assert.match(made[0] ?? "", /^plugin:menu\|new .*"text":"App".*"text":"Bearbeiten"/);
});