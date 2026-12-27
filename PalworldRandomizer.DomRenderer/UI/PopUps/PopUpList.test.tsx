import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { HasFocus } from "../Shared/TestFocus.ts";
import type { IPopUpRow } from "./IPopUpRow.ts";
import { PopUpList } from "./PopUpList.tsx";
import { OpensOnClick, OpensOnRightClick } from "./PopUpOpeners.ts";
import { AddPopovers, IsOpen, List, Rows } from "./TestPopovers.ts";

/** The id of the list of the tests. */
const _listId = "test-list";

/** The button that opens the list. */
function Opener(): HTMLElement {
    return screen.getByRole("button", { name: "Open" });
}

/** The place of the row with the focus, or -1 when no row has it. */
function FocusedPlace(): number {
    return Rows().findIndex(row => HasFocus(row));
}

/** Opens the closed list and closes the open one. */
function ToggleList(): void {
    act(() => {
        List().togglePopover();
    });
}

/**
 * Draws a list with the rows One, Two and Three, of which the current one has the check mark when it is given, and
 * returns what happened: each click on the button that acts and each pick, with whether the list was open then.
 */
function DrawList(current?: string, opensOnRightClick = false): readonly string[] {
    const happened: string[] = [];
    const rows = ["One", "Two", "Three"].map((name): IPopUpRow => ({
        Key: name,
        Content: name,
        ...current === undefined ? {} : { IsCurrent: name === current },
        OnPick: () => happened.push(`${name} ${IsOpen(List()) ? "open" : "closed"}`),
    }));
    const opener = opensOnRightClick
        ? OpensOnRightClick(_listId, () => happened.push("Clicked")) : OpensOnClick(_listId);
    render(<PopUpList Id={_listId} Name="Numbers" Alignment="Left" Rows={rows}>
        <button type="button" {...opener}>Open</button>
    </PopUpList>);
    return happened;
}

AddPopovers();
afterEach(cleanup);

await test("the list opens with the focus on its first row", () => {
    DrawList();
    Assert.equal(List().getAttribute("aria-label"), "Numbers");
    Assert.equal(FocusedPlace(), -1);
    ToggleList();
    Assert.equal(FocusedPlace(), 0);
});

await test("a list that marks a choice opens with the focus on it", () => {
    DrawList("Three");
    ToggleList();
    Assert.equal(FocusedPlace(), 2);
});

await test("the keys move the focus in the open list and stay in it", async () => {
    DrawList();
    ToggleList();
    await userEvent.keyboard("{ArrowDown}");
    Assert.equal(FocusedPlace(), 1);
    await userEvent.tab();
    Assert.equal(FocusedPlace(), 2);
    await userEvent.tab();
    Assert.equal(FocusedPlace(), 0);
    await userEvent.tab({ shift: true });
    Assert.equal(FocusedPlace(), 2);
    await userEvent.keyboard("{ArrowUp}");
    Assert.equal(FocusedPlace(), 1);
});

await test("a click on a row and Enter on the focused row close the list and then pick the row once", async () => {
    const happened = DrawList();
    ToggleList();
    await userEvent.click(screen.getByText("Two"));
    Assert.deepEqual(happened, ["Two closed"]);
    ToggleList();
    await userEvent.keyboard("{ArrowUp}{Enter}");
    Assert.deepEqual(happened, ["Two closed", "Three closed"]);
});

await test("an open list closes when the focus goes elsewhere in the page, and not when it goes to its button", () => {
    DrawList();
    ToggleList();
    act(() => {
        Opener().focus();
    });
    Assert.equal(IsOpen(List()), true);
    const elsewhere = document.createElement("input");
    document.body.append(elsewhere);
    act(() => {
        Rows()[0]?.focus();
        elsewhere.focus();
    });
    elsewhere.remove();
    Assert.equal(IsOpen(List()), false);
});

await test("a list that marks a choice checks its row alone, and another list checks none", () => {
    DrawList("Two");
    Assert.deepEqual(Rows().map(row => row.getAttribute("aria-checked")), ["false", "true", "false"]);
    Assert.deepEqual(Rows().map(row => row.getAttribute("role")), Array(3).fill("menuitemradio"));
    cleanup();
    DrawList();
    Assert.deepEqual(Rows().map(row => row.getAttribute("aria-checked")), [null, null, null]);
    Assert.deepEqual(Rows().map(row => row.getAttribute("role")), Array(3).fill("menuitem"));
});

await test("a button that opens the list on a click names it to the browser and takes the focus", () => {
    DrawList();
    Assert.equal(Opener().getAttribute("popovertarget"), List().id);
    Assert.equal(fireEvent.click(Opener()), true);
    Assert.ok(HasFocus(Opener()));
});

await test("a button that opens the list on a right-click acts on a plain click alone", async () => {
    const happened = DrawList(undefined, true);
    Assert.equal(fireEvent.click(Opener()), false);
    Assert.deepEqual(happened, ["Clicked"]);
    Assert.equal(IsOpen(List()), false);
    await userEvent.pointer({ keys: "[MouseRight]", target: Opener() });
    Assert.equal(IsOpen(List()), true);
    Assert.equal(FocusedPlace(), 0);
    await userEvent.pointer({ keys: "[MouseRight]", target: Opener() });
    Assert.equal(IsOpen(List()), false);
    Assert.deepEqual(happened, ["Clicked"]);
});