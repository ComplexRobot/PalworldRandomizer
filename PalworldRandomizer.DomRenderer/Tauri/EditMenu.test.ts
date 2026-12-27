import Assert from "node:assert/strict";
import { test } from "node:test";
import { SetEditMenu } from "./EditMenu.ts";
import { AnswerCommands } from "./TestCommands.ts";

await test("the menus on macOS have the texts of the language", async () => {
    const made: string[] = [];
    AnswerCommands((command, options) => {
        made.push(`${command} ${JSON.stringify(options)}`);
        return [1, "menu"];
    });
    await SetEditMenu({ WindowTitle: "App", EditMenuName: "Bearbeiten" });
    Assert.match(made[0] ?? "", /^plugin:menu\|new .*"text":"App".*"text":"Bearbeiten"/);
});