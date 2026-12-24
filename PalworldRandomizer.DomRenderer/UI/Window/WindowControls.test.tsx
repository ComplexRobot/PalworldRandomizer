import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { IHostWindow } from "../Host/IHostWindow.js";
import { WindowControls } from "./WindowControls.tsx";

/**
 * Draws the controls of a window with or without cursors over its edges, and with buttons of the UI or the system, and
 * returns what they ask the host for. Hands watchMaximized what follows whether the window is maximized.
 */
function DrawControls(needsEdgeCursors: boolean, buttons: IHostWindow["Buttons"] = "Drawn",
    watchMaximized: IHostWindow["WatchMaximized"] = () => undefined): readonly string[] {
    const asked: string[] = [];
    const frame: IHostWindow = {
        Buttons: buttons,
        NeedsEdgeCursors: needsEdgeCursors,
        SetTitle: title => asked.push(`Title ${title}`),
        Minimize: () => asked.push("Minimize"),
        ToggleMaximized: () => asked.push("ToggleMaximized"),
        Close: () => asked.push("Close"),
        WatchFullScreen: () => asked.push("WatchFullScreen"),
        WatchMaximized: watchMaximized,
        StartMove: press => asked.push(`Move ${press.type}`),
    };
    const texts = { MinimizeButtonName: "Minimize", MaximizeButtonName: "Maximize", CloseWindowButtonName: "Close" };
    render(<WindowControls Window={frame} Texts={texts} />);
    return asked;
}

/** The elements of the page with the class. */
function OfClass(name: string): readonly Element[] {
    return Array.from(document.getElementsByClassName(name));
}

/** Clicks each of the elements with the mouse button, given as user-event names it. */
async function ClickEach(elements: readonly Element[], button: "[MouseLeft]" | "[MouseRight]"): Promise<void> {
    for (const element of elements) {
        await userEvent.pointer({ keys: button, target: element });
    }
}

afterEach(cleanup);

await test("each window button asks for its own action once", async () => {
    const asked = DrawControls(false);
    await ClickEach(["Minimize", "Maximize", "Close"].map(name => screen.getByRole("button", { name })), "[MouseLeft]");
    Assert.deepEqual(asked, ["Minimize", "ToggleMaximized", "Close"]);
});

await test("a window with the buttons of the system gets a move area and no button of the UI", async () => {
    const asked = DrawControls(false, "System");
    Assert.deepEqual(screen.queryAllByRole("button"), []);
    await ClickEach(OfClass("move-area"), "[MouseLeft]");
    Assert.deepEqual(asked, ["Move mousedown"]);
});

await test("neither the Tab key nor a click gives a window button the keyboard focus", async () => {
    DrawControls(false);
    await userEvent.tab();
    Assert.equal(document.activeElement, document.body);
    await ClickEach(screen.getAllByRole("button"), "[MouseLeft]");
    Assert.equal(document.activeElement, document.body);
});

await test("the left button on the move area starts to move the window, and no other button does", async () => {
    const asked = DrawControls(true);
    await ClickEach(OfClass("move-area"), "[MouseLeft]");
    await ClickEach(OfClass("move-area"), "[MouseRight]");
    Assert.deepEqual(asked, ["Move mousedown"]);
});

await test("each side and each corner has a cursor in a window that needs them", () => {
    DrawControls(true);
    Assert.deepEqual(OfClass("window-edge").map(edge => edge.getAttribute("data-edge")), [
        "Left", "Top", "Right", "Bottom", "Left Top", "Right Top", "Left Bottom", "Right Bottom",
    ]);
});

await test("a maximized window has no edge over the page, and a restored one has each again", () => {
    const watchers: ((isMaximized: boolean) => void)[] = [];
    DrawControls(true, "Drawn", changed => watchers.push(changed));
    const [watcher] = watchers;
    Assert.ok(watcher);
    const counts = [true, false].map(isMaximized => {
        act(() => {
            watcher(isMaximized);
        });
        return OfClass("window-edge").length;
    });
    Assert.deepEqual(counts, [0, 8]);
});

await test("no edge has a cursor of the page in a window that shows its own", () => {
    DrawControls(false);
    Assert.deepEqual(OfClass("window-edge"), []);
});