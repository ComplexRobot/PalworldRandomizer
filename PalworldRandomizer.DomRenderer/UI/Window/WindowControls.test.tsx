import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { IHostWindow } from "../Host/IHostWindow.js";
import { WindowControls } from "./WindowControls.tsx";

/** Draws the controls of a window with its buttons on the side, and returns the list of what they ask the host for. */
function DrawControls(side: IHostWindow["ButtonSide"]): readonly string[] {
    const asked: string[] = [];
    const frame: IHostWindow = {
        ButtonSide: side,
        SetTitle: title => asked.push(`Title ${title}`),
        Minimize: () => asked.push("Minimize"),
        ToggleMaximized: () => asked.push("ToggleMaximized"),
        Close: () => asked.push("Close"),
        StartMove: press => asked.push(`Move ${press.type}`),
        StartResize: (press, edges) => asked.push(`Resize ${press.type} ${edges.join(" ")}`),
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
    const asked = DrawControls("Right");
    await ClickEach(["Minimize", "Maximize", "Close"].map(name => screen.getByRole("button", { name })), "[MouseLeft]");
    Assert.deepEqual(asked, ["Minimize", "ToggleMaximized", "Close"]);
});

await test("neither the Tab key nor a click gives a window button the keyboard focus", async () => {
    DrawControls("Right");
    await userEvent.tab();
    Assert.equal(document.activeElement, document.body);
    await ClickEach(screen.getAllByRole("button"), "[MouseLeft]");
    Assert.equal(document.activeElement, document.body);
});

await test("the left button on the move area starts to move the window, and no other button does", async () => {
    const asked = DrawControls("Left");
    await ClickEach(OfClass("move-area"), "[MouseLeft]");
    await ClickEach(OfClass("move-area"), "[MouseRight]");
    Assert.deepEqual(asked, ["Move pointerdown"]);
});

await test("each edge and each corner has a handle where the window buttons are on the right", async () => {
    const asked = DrawControls("Right");
    await ClickEach(OfClass("resize-handle"), "[MouseLeft]");
    Assert.deepEqual(asked, [
        "Left", "Top", "Right", "Bottom", "Left Top", "Right Top", "Left Bottom", "Right Bottom",
    ].map(edges => `Resize pointerdown ${edges}`));
});

await test("there is no handle where the window buttons are on the left", () => {
    DrawControls("Left");
    Assert.deepEqual(OfClass("resize-handle"), []);
});