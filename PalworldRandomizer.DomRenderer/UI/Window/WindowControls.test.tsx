import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { IHostWindow } from "../Host/IHostWindow.js";
import { TestWindow } from "../Host/TestHost.ts";
import { TestWatch } from "../Host/TestWatch.ts";
import { FocusedBox } from "../Shared/TestFocus.ts";
import { RunOnMac } from "../Shared/TestSystem.ts";
import { WindowControls } from "./WindowControls.tsx";

/** Draws the controls of the test window with the changes, and returns what they ask the host for. */
function DrawControls(changes: Partial<IHostWindow> = {}): readonly string[] {
    const asked: string[] = [];
    const texts = {
        MinimizeButtonName: "Minimize", MaximizeButtonName: "Maximize", RestoreButtonName: "Restore",
        CloseWindowButtonName: "Close",
    };
    render(<WindowControls Window={TestWindow(asked, changes)} Texts={texts}
        onContextMenu={mock.fn(() => asked.push("Menu"))} />);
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

await test("each window button asks for its own action once, and a right-click on it opens no menu", async () => {
    const asked = DrawControls();
    await ClickEach(["Minimize", "Maximize", "Close"].map(name => screen.getByRole("button", { name })), "[MouseLeft]");
    await ClickEach(OfClass("window-button"), "[MouseRight]");
    Assert.deepEqual(asked, ["Minimize", "ToggleMaximized", "Close"]);
});

await test("a window with the buttons of the system gets a move area and no button of the UI", async () => {
    const asked = DrawControls({ Buttons: "System" });
    Assert.equal(screen.queryAllByRole("button").length, 0);
    await ClickEach(OfClass("move-area"), "[MouseLeft]");
    Assert.deepEqual(asked, ["Move mousedown"]);
});

await test("neither the Tab key nor a click gives a window button the keyboard focus", async () => {
    DrawControls();
    await userEvent.tab();
    Assert.ok(document.activeElement === document.body);
    await ClickEach(screen.getAllByRole("button"), "[MouseLeft]");
    Assert.ok(document.activeElement === document.body);
});

await test("the move area and the room behind it move the window by the left button alone", async context => {
    const asked = DrawControls({ NeedsEdgeCursors: true });
    const box = FocusedBox(context);
    const places = ["move-area", "window-button-room"].flatMap(OfClass);
    await ClickEach(places, "[MouseLeft]");
    Assert.deepEqual(asked, ["Move mousedown", "Move mousedown"]);
    await ClickEach(places, "[MouseRight]");
    Assert.deepEqual(asked.slice(2), ["Menu", "Menu"]);
    Assert.ok(document.activeElement === box);
});

await test("a click with Control held moves no window on a Mac, where it is a right-click", async context => {
    RunOnMac(context);
    const asked = DrawControls();
    const user = userEvent.setup();
    await user.keyboard("{Control>}");

    for (const target of ["move-area", "window-button-room"].flatMap(OfClass)) {
        await user.pointer({ keys: "[MouseLeft]", target });
    }

    Assert.deepEqual(asked, []);
});

await test("each side and each corner has a cursor in a window that needs them", () => {
    DrawControls({ NeedsEdgeCursors: true });
    Assert.deepEqual(OfClass("window-edge").map(edge => edge.getAttribute("data-edge")), [
        "Left", "Top", "Right", "Bottom", "Left Top", "Right Top", "Left Bottom", "Right Bottom",
    ]);
});

await test("the maximize button shows two squares and the name Restore while the window is maximized", () => {
    const maximized = new TestWatch();
    DrawControls({ WatchMaximized: maximized.Watch });
    const button = screen.getByRole("button", { name: "Maximize" });
    const looks = [true, false].map(isMaximized => {
        maximized.Tell(isMaximized);
        return [button.getAttribute("aria-label"), button.textContent];
    });
    Assert.deepEqual(looks, [["Restore", "\uEB96"], ["Maximize", "\uE7EB"]]);
});

await test("a maximized window has no edge over the page, and a restored one has each again", () => {
    const maximized = new TestWatch();
    DrawControls({ NeedsEdgeCursors: true, WatchMaximized: maximized.Watch });
    const counts = [true, false].map(isMaximized => {
        maximized.Tell(isMaximized);
        return OfClass("window-edge").length;
    });
    Assert.deepEqual(counts, [0, 8]);
    cleanup();
    Assert.equal(maximized.Count, 0);
});

await test("no edge has a cursor of the page in a window that shows its own", () => {
    DrawControls();
    Assert.deepEqual(OfClass("window-edge"), []);
});