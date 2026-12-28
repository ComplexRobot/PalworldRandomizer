import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, fireEvent } from "@testing-library/react";
import type { GameFileName } from "../Host/GameFileName.js";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { TypeAtOnce } from "../Shared/TypeAtOnce.ts";
import { Status, TextBox } from "./TestBoxes.ts";
import { Settle } from "./TestSettle.ts";
import { StartApp } from "./TestStart.tsx";

/** Puts the path into the box of the file on the page that shows. */
async function EnterPath(name: GameFileName, path: string): Promise<void> {
    const press: KeyboardEventInit = { key: "Enter" };
    TypeAtOnce(TextBox(name), path);
    fireEvent.keyDown(TextBox(name), press);
    await Settle();
}

/** What Setup shows on the page that shows: the texts of both boxes and the line about the test. */
function Shown(): readonly (string | null)[] {
    return [TextBox("Archive").value, TextBox("Mappings").value, Status()];
}

AddLayout();
AddPopovers();
afterEach(cleanup);

await test("two tabs with Setup show the same files and the same state", async () => {
    const { Tabs: tabs, Tell: tell } = await StartApp();
    await EnterPath("Archive", "/a.pak");
    act(() => {
        tabs.Add();
        tabs.OpenPage(2, "Settings");
    });
    Assert.deepEqual(Shown().slice(0, 2), ["/a.pak", ""]);
    await EnterPath("Mappings", "/m.usmap");
    tell({ Kind: "Loading", GameVersion: "1.0" });
    const second = Shown();
    Assert.deepEqual(second, ["/a.pak", "/m.usmap", "Both files passed the test. Loading the game data."]);
    act(() => {
        tabs.SelectAt(0);
    });
    Assert.deepEqual(Shown(), second);
});