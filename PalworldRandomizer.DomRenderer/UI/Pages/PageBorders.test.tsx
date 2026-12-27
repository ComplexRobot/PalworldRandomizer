import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { AddAreaSizes } from "../Docking/TestAreaSize.ts";
import type { PointerPlace } from "../Shared/PointerPlace.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import type { TabCommands } from "../Tabs/TabCommands.ts";
import { NewThreeTabs } from "../Tabs/TestTabs.ts";
import { PageArea } from "./PageArea.tsx";
import { PageOf, PercentsOf } from "./TestPages.ts";
import { NewServices } from "./TestServices.ts";

/** The titles of the pages of the tabs 1, 2 and 3. */
const _first = "Settings";
const _second = "Pal Spawn Editor";
const _third = "New Tab";

/** The pixels of a rem in these tests. */
const _rem = 16;

/** What tells the events of the mouse with the left button down. */
const _pressed: Readonly<Pick<PointerEventInit, "pointerId" | "isPrimary" | "buttons">> =
    { pointerId: 1, isPrimary: true, buttons: 1 };

/** What a test does with the drawn page area. */
interface IDrawnPages {
    /** The tabs, of which 3 is selected. */
    readonly Tabs: TabCommands;

    /** Gives the area the width and the height in rem. */
    readonly SetSize: (width: number, height: number) => void;
}

/** Draws the page area of a window with the tabs 1, 2 and 3 in 100 by 100 rem. */
function DrawPages(): IDrawnPages {
    AddLayout();
    const reportSize = AddAreaSizes();
    const tabs = NewThreeTabs();
    tabs.OpenPage(1, "Settings");
    tabs.OpenPage(2, "SpawnEditor");
    render(<PageArea Tabs={tabs} Services={NewServices()} Texts={EnglishTexts}
        ErrorLog={{ ReportError: Assert.fail }} />);

    /** Reports the size to the area. */
    function SetSize(width: number, height: number): void {
        act(() => {
            reportSize(width, height);
        });
    }

    SetSize(100, 100);
    return { Tabs: tabs, SetSize };
}

/** The borders between the pages, without those in a page. */
function Borders(): readonly HTMLElement[] {
    return Array.from(document.querySelectorAll<HTMLElement>(".page-area > .docked-borders > .docked-border"));
}

/** The name, the direction and the position that each border tells a screen reader. */
function Told(): readonly (readonly (string | null)[])[] {
    return Borders().map(border =>
        ["aria-label", "aria-orientation", "aria-valuenow"].map(name => border.getAttribute(name)));
}

/** The only border between the pages. */
function Border(): HTMLElement {
    const [border, ...others] = Borders();
    Assert.ok(border);
    Assert.equal(others.length, 0);
    return border;
}

/** The mouse on the border of tab 1, moved by the distance in percent of the width of the area. */
function At(percent: number): PointerPlace {
    return { target: Border(), coords: { clientX: (33 + percent) * _rem, clientY: 10 } };
}

afterEach(cleanup);

await test("a border tells the pages before it, its direction and its position", () => {
    const { Tabs: tabs } = DrawPages();
    Assert.deepEqual(Told(), []);
    act(() => {
        tabs.Dock(1, "Left");
    });
    Assert.deepEqual(Told(), [[_first, "vertical", "33"]]);
    act(() => {
        tabs.Dock(2, "Bottom");
    });
    Assert.deepEqual(Told(), [[[_first, _third].join(", "), "horizontal", "67"], [_first, "vertical", "33"]]);
});

await test("a border after the middle goes by the page that shows there", () => {
    const { Tabs: tabs } = DrawPages();
    act(() => {
        tabs.Dock(1, "Right");
    });
    Assert.deepEqual(Told(), [[_third, "vertical", "67"]]);
    act(() => {
        tabs.Select(2);
    });
    Assert.deepEqual(Told(), [[_second, "vertical", "67"]]);
});

await test("both pages follow a dragged border, and the page in use stays in use", async () => {
    const { Tabs: tabs } = DrawPages();
    act(() => {
        tabs.Dock(1, "Left");
    });
    const user = userEvent.setup();
    await user.pointer([{ keys: "[MouseLeft>]", ...At(0) }, At(10)]);
    Assert.deepEqual([PercentsOf(1), PercentsOf(3)], [[0, 0, 43, 100], [43, 0, 57, 100]]);
    Assert.equal(PageOf(3).parentElement?.dataset.inUse, "true");
    await user.pointer("[/MouseLeft]");
    await user.pointer(At(30));
    Assert.deepEqual([PercentsOf(1), PercentsOf(3)], [[0, 0, 43, 100], [43, 0, 57, 100]]);
    Assert.equal(tabs.State.getState().SelectedId, 3);
});

await test("the keys move the border with the focus as far as each page keeps its least size", async () => {
    const { Tabs: tabs } = DrawPages();
    act(() => {
        tabs.Dock(1, "Left");
    });
    Border().focus();
    await userEvent.keyboard("{ArrowRight>7/}");
    Assert.deepEqual(PercentsOf(1), [0, 0, 40, 100]);
    await userEvent.keyboard("{Home}");
    Assert.deepEqual([PercentsOf(1), PercentsOf(3)], [[0, 0, 20, 100], [20, 0, 80, 100]]);
    await userEvent.keyboard("{End}");
    Assert.deepEqual([PercentsOf(1), PercentsOf(3)], [[0, 0, 80, 100], [80, 0, 20, 100]]);
    Assert.ok(document.activeElement === Border());
    Assert.equal(tabs.State.getState().SelectedId, 3);
});

await test("a smaller area keeps each page at its least size, one without room has no border", () => {
    const { Tabs: tabs, SetSize: setSize } = DrawPages();
    act(() => {
        tabs.Dock(1, "Left");
    });
    const { Arrangement: before } = tabs.State.getState();
    setSize(50, 50);
    Assert.deepEqual([PercentsOf(1), PercentsOf(3)], [[0, 0, 40, 100], [40, 0, 60, 100]]);
    setSize(39, 50);
    Assert.deepEqual([Borders().length, PercentsOf(3)], [0, [0, 0, 100, 100]]);
    setSize(100, 100);
    Assert.deepEqual([PercentsOf(1), PercentsOf(3)], [[0, 0, 33, 100], [33, 0, 67, 100]]);
    Assert.equal(tabs.State.getState().Arrangement, before);
});

await test("the page in use takes the focus of a border that goes", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const { Tabs: tabs, SetSize: setSize } = DrawPages();
    const box = screen.getByRole("textbox", { name: "Search pages" });
    act(() => {
        tabs.Dock(1, "Left");
    });
    Border().focus();
    setSize(39, 50);
    Assert.equal(Borders().length, 0);
    Assert.ok(document.activeElement === box);
    setSize(100, 100);
    Border().focus();
    act(() => {
        tabs.Close(1);
    });
    Assert.equal(Borders().length, 0);
    Assert.ok(document.activeElement === box);
});

await test("a page that closes during a drag ends it, and Escape then brings no sizes back", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const { Tabs: tabs } = DrawPages();
    act(() => {
        tabs.Dock(1, "Left");
        tabs.Dock(2, "Right");
    });
    const [border] = Borders();
    Assert.ok(border);
    const press: PointerEventInit = { ..._pressed, button: 0, clientX: 300 };
    const move: PointerEventInit = { ..._pressed, button: -1, clientX: 380 };
    const escape: KeyboardEventInit = { key: "Escape", code: "Escape" };
    fireEvent.pointerDown(border, press);
    fireEvent.pointerMove(border, move);
    Assert.equal(border.dataset.dragged, "true");
    act(() => {
        tabs.Close(2);
    });
    const { Arrangement: before } = tabs.State.getState();
    fireEvent.keyDown(document.body, escape);
    Assert.equal(tabs.State.getState().Arrangement, before);
    Assert.equal(Border().dataset.dragged, "false");
});

await test("no page is drawn anew while a border moves, and each keeps its text and its selection", async () => {
    const { Tabs: tabs } = DrawPages();
    act(() => {
        tabs.Dock(1, "Left");
        tabs.SearchIn(3, "pals");
    });
    const pages = [1, 3].map(PageOf);
    const box = screen.getByRole<HTMLInputElement>("textbox", { name: "Search pages" });
    box.setSelectionRange(1, 3);
    Border().focus();
    await userEvent.keyboard("{ArrowRight>3/}");
    Assert.deepEqual([box.isConnected, box.value, box.selectionStart, box.selectionEnd], [true, "pals", 1, 3]);
    Assert.ok([1, 3].map(PageOf).every((page, place) => page === pages[place]));
});