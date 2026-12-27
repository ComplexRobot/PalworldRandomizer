import Assert from "node:assert/strict";
import { afterEach, beforeEach, mock, test } from "node:test";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { App } from "../App.tsx";
import { AddAreaSizes } from "../Docking/TestAreaSize.ts";
import { TestHost } from "../Host/TestHost.ts";
import { NewServices } from "../Pages/TestServices.ts";
import type { PointerPlace } from "../Shared/PointerPlace.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { MoveWithoutButton, ReleaseAtOnce } from "../Shared/TestReleases.ts";
import { ToastCommands } from "../Toasts/ToastCommands.ts";
import { DockedEdge } from "./DockedTabs.ts";
import type { TabCommands } from "./TabCommands.ts";
import { EntrySize, LayOutEntries } from "./TestDragLayout.ts";
import { NewThreeTabs } from "./TestTabs.ts";

/** The middle of the page area below the strip, in the window of jsdom, which is 1024 pixels wide and 768 high. */
const _middle: readonly [number, number] = [500, 400];

/** A point near each edge of the page area below the strip. */
const _edgePoints = {
    Left: [10, 400], Right: [1010, 400], Top: [500, 130], Bottom: [500, 760],
} as const;

/** The point near the left edge, as an event of the mouse takes it. */
const _leftEdge: Readonly<Pick<MouseEventInit, "clientX" | "clientY">> = { clientX: 10, clientY: 400 };

/** What tells the events of the mouse from those of other pointers. */
const _mouse: Readonly<Pick<PointerEventInit, "pointerId" | "isPrimary">> = { pointerId: 1, isPrimary: true };

/** Draws the UI of a window with the tabs 1, 2 and 3, of which 3 is selected. */
function DrawApp(): TabCommands {
    const tabs = NewThreeTabs();
    LayOutEntries();
    render(<App Host={TestHost()} Tabs={tabs} Services={NewServices()} Toasts={new ToastCommands()}
        Texts={EnglishTexts} />);
    return tabs;
}

/** The press of the left button on the tab at the place in the strip, counted from 0. */
function PressOn(place: number): PointerPlace {
    const target = screen.getAllByRole("tab")[place];
    Assert.ok(target);
    return { keys: "[MouseLeft>]", target, coords: { clientX: (place + 0.5) * EntrySize, clientY: EntrySize / 2 } };
}

/** The pointer at the point of the window, whose moves the strip gets during a drag. */
function At([left, top]: readonly [number, number]): PointerPlace {
    return { target: screen.getByRole("tablist"), coords: { clientX: left, clientY: top } };
}

/** The style of the highlighted area, or undefined while none shows. */
function AreaStyle(): string | null | undefined {
    return document.querySelector(".drop-area")?.getAttribute("style");
}

/** The style that puts the page of the selected tab at its place. */
function PageStyle(): string | null | undefined {
    return document.querySelector(".page-place[data-in-use=true]")?.getAttribute("style");
}

/** The numbers of the tabs in the order of the strip. */
function Order(tabs: TabCommands): readonly number[] {
    return tabs.State.getState().Tabs.map(tab => tab.Id);
}

/** The edge at which the tab of the number is docked, or null while it is not. */
function EdgeOf(tabs: TabCommands, id: number): string | null {
    return DockedEdge(tabs.State.getState(), id);
}

beforeEach(AddLayout);
afterEach(() => {
    cleanup();
    mock.restoreAll();
});

await test("the highlighted area shows the place that the page then gets at each edge and in the middle", async () => {
    const tabs = DrawApp();
    const user = userEvent.setup();
    const places = new Set<string>();

    for (const [edge, point] of [...Object.entries(_edgePoints), [null, _middle] as const]) {
        Assert.equal(AreaStyle(), undefined);
        await user.pointer([PressOn(2), At(point)]);
        const shown = AreaStyle();
        await user.pointer("[/MouseLeft]");
        Assert.equal(EdgeOf(tabs, 3), edge);
        Assert.ok(shown);
        Assert.equal(shown, PageStyle());
        places.add(shown);
    }

    Assert.equal(places.size, Object.keys(_edgePoints).length + 1);
    Assert.equal(AreaStyle(), undefined);
    Assert.deepEqual(Order(tabs), [1, 2, 3]);
});

await test("Escape during a drag puts the tab back, docks nothing and reaches nothing else", async () => {
    const tabs = DrawApp();
    const user = userEvent.setup();
    const onKeyDown = mock.fn();
    document.addEventListener("keydown", onKeyDown);

    for (const point of [[10, 50], _edgePoints.Left] as const) {
        await user.pointer([PressOn(2), At([10, 50])]);
        Assert.deepEqual(Order(tabs), [3, 1, 2]);
        await user.pointer(At(point));
        await user.keyboard("{Escape}");
        Assert.equal(AreaStyle(), undefined);
        Assert.deepEqual(Order(tabs), [1, 2, 3]);
        await user.pointer([At(_edgePoints.Right), "[/MouseLeft]"]);
        Assert.equal(EdgeOf(tabs, 3), null);
    }

    Assert.equal(onKeyDown.mock.callCount(), 0);
    await user.pointer(PressOn(2));
    await user.keyboard("{Escape}");
    await user.pointer("[/MouseLeft]");
    document.removeEventListener("keydown", onKeyDown);
    Assert.equal(onKeyDown.mock.callCount(), 1);
});

await test("a cancel, a lost capture and a window that loses the focus end a drag over the pages", async () => {
    const tabs = DrawApp();
    const user = userEvent.setup();

    for (const end of ["pointerCancel", "lostPointerCapture", "blur"] as const) {
        await user.pointer([PressOn(2), At(_edgePoints.Left)]);
        Assert.ok(AreaStyle());
        fireEvent[end](end === "blur" ? window : screen.getByRole("tablist"), _mouse);
        Assert.equal(AreaStyle(), undefined);
        await user.pointer("[/MouseLeft]");
        Assert.equal(EdgeOf(tabs, 3), null);
    }

    Assert.deepEqual(Order(tabs), [1, 2, 3]);
});

await test("a docked tab that closes while it is dragged over the pages takes the area away", async () => {
    const tabs = DrawApp();
    const user = userEvent.setup();
    act(() => {
        tabs.Dock(3, "Left");
    });
    await user.pointer([PressOn(2), At(_edgePoints.Left)]);
    Assert.ok(AreaStyle());
    act(() => {
        tabs.Close(3);
    });
    Assert.equal(AreaStyle(), undefined);
    Assert.ok(screen.queryByRole("alert") === null);
    await user.pointer("[/MouseLeft]");
    act(() => {
        tabs.Restore(3);
    });
    Assert.equal(EdgeOf(tabs, 3), "Left");
});

await test("the window scrolls to the pages once when a drag comes over them", async context => {
    const scroll = context.mock.method(Element.prototype, "scrollIntoView");
    DrawApp();
    const user = userEvent.setup();
    const before = scroll.mock.callCount();
    await user.pointer([PressOn(2), At(_edgePoints.Left), At(_middle), At(_edgePoints.Right)]);
    Assert.equal(scroll.mock.callCount(), before + 1);
    await user.pointer("[/MouseLeft]");
});

await test("a drag whose first move already lies on the pages goes on from there", async () => {
    const tabs = DrawApp();
    const user = userEvent.setup();
    const [left, top] = _edgePoints.Left;
    await user.pointer([PressOn(2), { target: document.body, coords: { clientX: left, clientY: top } }]);
    Assert.ok(AreaStyle());
    await user.pointer([At(_edgePoints.Left), "[/MouseLeft]"]);
    Assert.equal(EdgeOf(tabs, 3), "Left");
    await user.pointer({ target: document.body, coords: { clientX: 500, clientY: top } });
    Assert.equal(AreaStyle(), undefined);
});

await test("a release right after a move without the button docks the tab where the pointer came up", async () => {
    const tabs = DrawApp();

    for (const moves of [[PressOn(2)], [PressOn(2), At(_middle)]]) {
        await userEvent.pointer(moves);
        ReleaseAtOnce(document.body, _leftEdge);
        Assert.equal(EdgeOf(tabs, 3), "Left");
        Assert.equal(AreaStyle(), undefined);
        act(() => {
            tabs.Undock(3);
        });
    }
});

await test("a drag whose release the page missed docks nothing once the moves without the button go on", async () => {
    const tabs = DrawApp();
    const strip = screen.getByRole("tablist");
    await userEvent.pointer([PressOn(2), At(_edgePoints.Left)]);
    MoveWithoutButton(strip, _leftEdge, 1000);
    Assert.ok(AreaStyle());
    MoveWithoutButton(strip, _leftEdge, 1101);
    Assert.equal(AreaStyle(), undefined);
    ReleaseAtOnce(strip, _leftEdge);
    Assert.equal(EdgeOf(tabs, 3), null);
});

await test("the release of the left button docks the tab while the middle button is down", async () => {
    const tabs = DrawApp();
    const release: PointerEventInit = { ..._leftEdge, ..._mouse, button: 0, buttons: 4 };
    await userEvent.pointer([PressOn(2), At(_middle)]);
    fireEvent.pointerMove(screen.getByRole("tablist"), release);
    Assert.equal(EdgeOf(tabs, 3), "Left");
});

await test("in a window too small for all pages, the area shows that the page gets all of it", async () => {
    const reportSize = AddAreaSizes();
    const tabs = DrawApp();
    const user = userEvent.setup();

    for (const [edge, point] of Object.entries(_edgePoints)) {
        await user.pointer([PressOn(2), At(point)]);
        const divided = AreaStyle();
        act(() => {
            reportSize(39, 19);
        });
        const shown = AreaStyle();
        await user.pointer("[/MouseLeft]");
        Assert.equal(EdgeOf(tabs, 3), edge);
        Assert.ok(shown);
        Assert.notEqual(shown, divided);
        Assert.equal(shown, PageStyle());
        Assert.equal(screen.getAllByRole("tabpanel").length, 1);
    }
});