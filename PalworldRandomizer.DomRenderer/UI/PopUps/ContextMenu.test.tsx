import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { FocusedBox } from "../Shared/TestFocus.ts";
import { ClosePopUps } from "./ClosePopUps.ts";
import { ContextMenu } from "./ContextMenu.tsx";
import { PopUpList } from "./PopUpList.tsx";
import { AddPopovers, IsOpen, List, Rows } from "./TestPopovers.ts";

/** Draws a menu at a point with the rows One, a dimmed Two and Three, and returns what happened, each pick by name. */
function DrawMenu(owner: Element | null = document.body): readonly string[] {
    const happened: string[] = [];
    const rows = ["One", "Two", "Three"].map(name => ({
        Key: name,
        Content: name,
        IsDisabled: name === "Two",
        StartsGroup: name === "Three",
        OnPick: () => happened.push(name),
    }));
    render(<ContextMenu Name="Numbers" Point={{ Left: 30, Top: 20 }} Owner={owner} Rows={rows}
        OnClose={mock.fn(() => happened.push("Closed"))} />);
    return happened;
}

AddPopovers();
afterEach(cleanup);

await test("the menu opens at its point with the focus on its first row, and lights its element", () => {
    DrawMenu();
    Assert.ok(IsOpen(List()));
    Assert.deepEqual([List().style.left, List().style.top], ["30px", "20px"]);
    Assert.ok(document.activeElement === Rows()[0]);
    Assert.equal(screen.getAllByRole("separator").length, 1);
    Assert.equal(document.body.hasAttribute("data-menu-open"), true);
    cleanup();
    Assert.equal(document.body.hasAttribute("data-menu-open"), false);
});

await test("a menu whose owner lacks the focus takes it, and Down marks its first row and Up its last", async () => {
    for (const [key, place] of [["ArrowDown", 0], ["ArrowUp", 2]] as const) {
        DrawMenu(null);
        Assert.ok(document.activeElement === List());
        await userEvent.keyboard(`{${key}}`);
        Assert.ok(document.activeElement === Rows()[place]);
        cleanup();
    }
});

await test("a pick gives the focus back, closes the menu and acts, and a dimmed row does nothing", async context => {
    const box = FocusedBox(context);
    const happened = DrawMenu();
    await userEvent.click(screen.getByText("Two"));
    Assert.deepEqual(happened, []);
    await userEvent.click(screen.getByText("Three"));
    Assert.deepEqual(happened.slice(-2), ["Closed", "Three"]);
    Assert.ok(document.activeElement === box);
});

await test("Escape and a press outside the menu close it and give the focus back", async context => {
    const box = FocusedBox(context);

    for (const leave of [() => userEvent.keyboard("{Escape}"), () => userEvent.click(box)]) {
        const happened = DrawMenu();
        Assert.ok(document.activeElement !== box);
        await leave();
        Assert.equal(happened[0], "Closed");
        Assert.ok(document.activeElement === box);
        cleanup();
    }
});

await test("the menu closes with each other pop-up of the page and gives the focus back", context => {
    const box = FocusedBox(context);
    const happened = DrawMenu();
    ClosePopUps();
    Assert.equal(happened[0], "Closed");
    Assert.ok(document.activeElement === box);
});

await test("Escape gives the focus to the button of a list that was open, and does nothing else", () => {
    render(<PopUpList Id="List" Name="List" Alignment="Left" Rows={[{ Key: 1, Content: "Row", OnPick: mock.fn() }]}>
        <button type="button">Opener</button>
    </PopUpList>);
    List().togglePopover();
    Assert.ok(document.activeElement === Rows()[0]);
    DrawMenu();
    const press = new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true });
    Assert.equal(screen.getByText("One").dispatchEvent(press), false);
    Assert.ok(document.activeElement === screen.getByText("Opener"));
});

await test("a focus that goes elsewhere closes the menu, also after the focused row left the page", context => {
    const box = FocusedBox(context);
    const happened = DrawMenu();
    screen.getByText("One").remove();
    box.focus();
    Assert.equal(happened[0], "Closed");
    Assert.ok(document.activeElement === box);
});

await test("a right-click in the menu neither closes it nor opens the menu of the browser", async () => {
    const onMenu = mock.fn((event: Event) => event.defaultPrevented);
    const happened = DrawMenu();
    window.addEventListener("contextmenu", onMenu, { once: true });
    await userEvent.pointer({ keys: "[MouseRight]", target: screen.getByText("One") });
    Assert.deepEqual(onMenu.mock.calls.map(call => call.result), [true]);
    Assert.deepEqual(happened, []);
});