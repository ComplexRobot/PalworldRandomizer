import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { FileDrag } from "../Host/FileDrag.js";
import type { GameFileName } from "../Host/GameFileName.js";
import type { IGameFile } from "../Host/IGameFile.js";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { DiskName, GameFileNames } from "./GameFileNames.ts";
import { Box, Marked, Status, TextBox, TypePath, Warning } from "./TestBoxes.ts";
import { Settle } from "./TestSettle.ts";
import { StartApp } from "./TestStart.tsx";

/** The place of the pointer over the box of each file, and one beside the boxes. */
const _places = { Archive: 1, Mappings: 2, Nowhere: 3 } as const;

/** Lets each box lie at its place, since jsdom lays nothing out. */
function LayOutBoxes(): void {
    Object.defineProperty(document, "elementsFromPoint", {
        configurable: true,

        /** The elements at the place, from the front. */
        value(left: number) {
            const name = GameFileNames.find(file => _places[file] === left);
            return name === undefined ? [document.body] : [TextBox(name), Box(name), document.body];
        },
    });
}

/** The step of a drag at the place, which drops the files, if any. */
function DragAt(place: keyof typeof _places, ...names: readonly string[]): FileDrag {
    const point = { Left: _places[place], Top: 0 };
    return names.length === 0 ? { Kind: "Over", Place: point }
        : { Kind: "Dropped", Place: point, Files: names.map((name): IGameFile => ({ Text: name })) };
}

/** Tells the UI the step of the drag, and returns whether a box takes the files there. */
function Drag(files: Pick<Awaited<ReturnType<typeof StartApp>>["Files"], "Drag">, step: FileDrag): boolean {
    let isTaken = false;
    act(() => {
        isTaken = files.Drag(step);
    });
    return isTaken;
}

/** The button that opens the dialog for the file. */
function DialogButton(name: GameFileName, text = "Choose file"): HTMLElement {
    return screen.getByRole("button", { name: `${text} ${DiskName(name)}` });
}

/** The texts of both boxes. */
function BoxTexts(): readonly string[] {
    return [TextBox("Archive").value, TextBox("Mappings").value];
}

AddLayout();
AddPopovers();
afterEach(cleanup);

await test("a typed path counts on Enter and when the user leaves the box, and is kept once", async () => {
    const { Files: files, Requests: requests } = await StartApp();
    await userEvent.type(TextBox("Archive"), "/games/Pal-Windows.pak");
    Assert.deepEqual(files.Asked, []);
    await userEvent.keyboard("{Enter}");
    Assert.deepEqual(files.Asked, ["Keep Archive /games/Pal-Windows.pak"]);
    await userEvent.type(TextBox("Mappings"), " /games/Mappings.usmap ");
    await userEvent.tab();
    await Settle();
    Assert.deepEqual(files.Asked.slice(1), ["Keep Mappings /games/Mappings.usmap"]);
    Assert.deepEqual(BoxTexts(), ["/games/Pal-Windows.pak", "/games/Mappings.usmap"]);
    Assert.deepEqual(requests.map(request => [request.Files.Archive.Text, request.Files.Mappings.Text]),
        [["/games/Pal-Windows.pak", "/games/Mappings.usmap"]]);
    await userEvent.type(TextBox("Archive"), "{Enter}");
    Assert.equal(files.Asked.length, 2);
});

await test("a typed path counts when another tab comes on the screen", async () => {
    const { Files: files, Tabs: tabs } = await StartApp();
    await userEvent.type(TextBox("Archive"), "/a.pak");
    act(() => {
        tabs.Add();
    });
    await Settle();
    Assert.deepEqual(files.Asked, ["Keep Archive /a.pak"]);
});

await test("an emptied box during a test ends the test, forgets the file and has a warning", async () => {
    const { Files: files, Requests: requests, Tell: tell } = await StartApp();
    await TypePath("Archive", "/a.pak");
    await TypePath("Mappings", "/m.usmap");
    tell({ Kind: "Testing" });
    Assert.equal(Status(), "Testing the files.");
    await userEvent.clear(TextBox("Archive"));
    await userEvent.tab();
    await Settle();
    Assert.equal(files.Asked.at(-1), "Keep Archive none");
    Assert.deepEqual(requests.map(request => request.IsEnded), [true]);
    Assert.match(Warning("Archive") ?? "", /^The app needs Pal-Windows\.pak/);
    Assert.equal(Warning("Mappings"), null);
    Assert.equal(Status(), "The test starts once the app can open both files.");
    Assert.ok(screen.getByRole<HTMLButtonElement>("button", { name: "Test again" }).disabled);
});

await test("the button opens the dialog, whose file goes into the box, and a cancel changes nothing", async () => {
    const { Files: files } = await StartApp();
    await userEvent.click(DialogButton("Archive"));
    Assert.deepEqual(files.Asked, ["Choose Archive"]);
    Assert.deepEqual(BoxTexts(), ["", ""]);
    cleanup();
    const { Files: chosen } = await StartApp({
        Files: { Choose: name => Promise.resolve({ Text: `${name}.chosen` }) },
    });
    await userEvent.click(DialogButton("Mappings"));
    await Settle();
    Assert.deepEqual(BoxTexts(), ["", "Mappings.chosen"]);
    Assert.deepEqual(chosen.Asked, ["Keep Mappings Mappings.chosen"]);
});

await test("Setup has a switch to all files only for a host whose dialog lacks one", async () => {
    await StartApp();
    Assert.ok(screen.queryByRole("checkbox") === null);
    cleanup();
    const { Files: files } = await StartApp({ Files: { HasAllFilesChoice: false } });
    await userEvent.click(DialogButton("Archive"));
    await userEvent.click(screen.getByRole("checkbox", { name: "Show all files in the dialog" }));
    await userEvent.click(DialogButton("Mappings"));
    Assert.deepEqual(files.Asked, ["Choose Archive", "Choose Mappings among all files"]);
});

await test("a file that the host cannot keep works, and Setup says to choose it again on the next visit", async () => {
    await StartApp({
        Files: {
            Keep: (name, file) => Promise.resolve(file?.Text !== `${name}.unkept`),
            ChooseUnkept: name => Promise.resolve({ Text: `${name}.unkept` }),
        },
    });
    await userEvent.click(DialogButton("Archive", "Choose in a blocked folder"));
    await Settle();
    Assert.equal(TextBox("Archive").value, "Archive.unkept");
    Assert.equal(Warning("Archive"), null);
    Assert.ok(screen.getByText("The app cannot keep Pal-Windows.pak. Choose the file again on your next visit."));
    await TypePath("Archive", "/a.pak");
    Assert.ok(screen.queryByText(/on your next visit/) === null);
});

await test("a host without typed paths and without a test has boxes to read, and no line about a test", async () => {
    await StartApp({ Files: { FileAt: null }, LacksGameData: true });
    Assert.ok(TextBox("Archive").readOnly);
    Assert.equal(TextBox("Archive").placeholder, "Choose the file, or drop it here");
    Assert.equal(Status(), null);
    Assert.ok(screen.queryByRole("button", { name: "Test again" }) === null);
});

await test("the box under the dragged files shows that it takes them, and the host learns it", async () => {
    LayOutBoxes();
    const { Files: files } = await StartApp();
    const steps: readonly FileDrag[] =
        [DragAt("Archive"), DragAt("Mappings"), DragAt("Nowhere"), DragAt("Archive"), { Kind: "Left" }];
    const shown = steps.map(step => [Drag(files, step), ...Marked("data-dragged-over")]);
    Assert.deepEqual(shown, [[true, "Archive"], [true, "Mappings"], [false], [true, "Archive"], [false]]);
});

await test("one dropped file goes into the box under it, and several go by their endings", async () => {
    LayOutBoxes();
    const { Files: files } = await StartApp();
    const drops: readonly (readonly [FileDrag, readonly string[]])[] = [
        [DragAt("Nowhere", "Lost.pak"), ["", ""]],
        [DragAt("Mappings", "Any.name"), ["", "Any.name"]],
        [DragAt("Mappings", "Notes.txt", "New.USMAP", "First.pak", "Second.pak"), ["First.pak", "New.USMAP"]],
        [DragAt("Archive", "One.txt", "Two.txt"), ["First.pak", "New.USMAP"]],
    ];

    for (const [drop, texts] of drops) {
        Drag(files, DragAt("Archive"));
        Drag(files, drop);
        await Settle();
        Assert.deepEqual(BoxTexts(), texts);
        Assert.deepEqual(Marked("data-dragged-over"), []);
    }
});

await test("two tabs with Setup show the same files and the same state", async () => {
    const { Tabs: tabs, Tell: tell } = await StartApp();
    await TypePath("Archive", "/a.pak");
    act(() => {
        tabs.Add();
        tabs.OpenPage(2, "Settings");
    });
    Assert.deepEqual(BoxTexts(), ["/a.pak", ""]);
    await TypePath("Mappings", "/m.usmap");
    tell({ Kind: "Loading", GameVersion: "1.0" });
    const second = [...BoxTexts(), Status()];
    act(() => {
        tabs.SelectAt(0);
    });
    Assert.deepEqual([...BoxTexts(), Status()], second);
    Assert.deepEqual(second, ["/a.pak", "/m.usmap", "Both files passed the test. Loading the game data."]);
});