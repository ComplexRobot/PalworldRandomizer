import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { GameFileName } from "../Host/GameFileName.js";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { DiskName } from "./GameFileNames.ts";
import { TextBox, TypePath, Warning } from "./TestBoxes.ts";
import { Settle } from "./TestSettle.ts";
import { StartApp } from "./TestStart.tsx";

/** What Setup says about a file that is not at its place. */
const _missing = /^Pal-Windows\.pak is not at its place/;

/** The button that opens the dialog for the file. */
function DialogButton(name: GameFileName): HTMLElement {
    return screen.getByRole("button", { name: `Choose file ${DiskName(name)}` });
}

/** The elements that describe the text box of the archive to a screen reader. */
function Descriptions(): readonly (HTMLElement | null)[] {
    return (TextBox("Archive").getAttribute("aria-describedby") ?? "").split(" ")
        .map(id => document.getElementById(id));
}

AddLayout();
AddPopovers();
afterEach(cleanup);

await test("the Tab key after a typed path goes on to the next control when the warning goes", async () => {
    await StartApp();
    Assert.notEqual(Warning("Archive"), null);
    await userEvent.type(TextBox("Archive"), "/a.pak");
    await userEvent.tab();
    await Settle();
    Assert.equal(Warning("Archive"), null);
    Assert.ok(document.activeElement === DialogButton("Mappings"));
});

await test("the Tab key after a typed path goes to a warning that stays", async () => {
    await StartApp({ Files: { Check: () => Promise.resolve("Missing") } });
    await userEvent.type(TextBox("Archive"), "/gone.pak");
    await userEvent.tab();
    await Settle();
    Assert.match(Warning("Archive") ?? "", _missing);
    Assert.equal(document.activeElement?.getAttribute("aria-label"), Warning("Archive"));
});

await test("a screen reader hears why the app cannot open a file, and hears it again at the text box", async () => {
    await StartApp({ Files: { Check: file => Promise.resolve(file.Text === "/a.pak" ? null : "Missing") } });
    const [, note] = Descriptions();
    await TypePath("Archive", "/gone.pak");
    Assert.ok(note && Descriptions()[1] === note);
    Assert.equal(note.getAttribute("aria-live"), "polite");
    Assert.match(note.textContent, _missing);
    await TypePath("Archive", "/a.pak");
    Assert.equal(note.textContent, "");
});

await test("a screen reader hears that the app cannot remember a file", async () => {
    await StartApp({ Files: { Keep: () => Promise.resolve(false) } });
    await TypePath("Archive", "/a.pak");
    Assert.match(Descriptions()[1]?.textContent ?? "", /^The app cannot remember Pal-Windows\.pak/);
});