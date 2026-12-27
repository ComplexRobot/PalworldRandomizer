import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { TestPageArea } from "../Pages/TestPageArea.tsx";
import { AddPopovers, IsOpen } from "../PopUps/TestPopovers.ts";
import type { MousePoint } from "../Shared/MousePoint.ts";
import type { PointerPlace } from "../Shared/PointerPlace.ts";
import { HasFocus } from "../Shared/TestFocus.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { ReleaseAtOnce } from "../Shared/TestReleases.ts";
import { SelectedTab } from "../Tabs/SelectedTab.ts";
import { TabCommands } from "../Tabs/TabCommands.ts";
import type { Arrangement } from "./Arrangement.ts";
import { MovePart } from "./MoveRules.ts";
import { PartPlace } from "./PartPlaces.ts";
import { AddAreaSizes } from "./TestAreaSize.ts";
import { PixelsOf } from "./TestLengths.ts";

/** The top, the width and the height of the page in pixels, which jsdom does not lay out. Its left side is at 0. */
const _page = { Top: 100, Width: 1000, Height: 600 } as const;

/** Where the user takes hold of the title in the first arrangement, 10 pixels below the top edge of the page. */
const _onTitle: MousePoint = { clientX: 900, clientY: 110 };

/** A point in the main part of the page, near its left end. */
const _leftOfMain: MousePoint = { clientX: 100, clientY: 500 };

/** Where the user takes hold of the title of a panel that covers the main part of the small page. */
const _onSmallTitle: MousePoint = { clientX: 100, clientY: 140 };

/** A point at the left edge of the small page. */
const _smallLeftEdge: MousePoint = { clientX: 5, clientY: 400 };

/** The arrangement of the page in the selected tab. */
function ArrangementOf(tabs: TabCommands): Arrangement {
    return SelectedTab(tabs.State.getState()).Page.Arrangement;
}

/** Puts the page and its parts, which all are open, at their places in the window. */
function LayOutParts(tabs: TabCommands): void {
    mock.method(Element.prototype, "getBoundingClientRect", function (this: Element) {
        const name = this.getAttribute("data-part");

        if (name === null) {
            return new DOMRect(0, _page.Top, _page.Width, _page.Height);
        }

        const { Place: place } = PartPlace(ArrangementOf(tabs), name);
        return new DOMRect(PixelsOf(place.Left, _page.Width), _page.Top + PixelsOf(place.Top, _page.Height),
            PixelsOf(place.Width, _page.Width), PixelsOf(place.Height, _page.Height));
    });
}

/** Puts a small page, the strip of the status at its top and the panel that covers its main part at their places. */
function LayOutSmallPage(): void {
    const areas = new Map([
        ["Main", new DOMRect(0, 132, 480, 568)],
        ["GenerationStatus", new DOMRect(0, 100, 480, 32)],
    ]);
    mock.method(Element.prototype, "getBoundingClientRect", function (this: Element) {
        return areas.get(this.getAttribute("data-part") ?? "") ?? new DOMRect(0, 100, 480, 600);
    });
}

/** Draws the Generate page, with the status above the main part and the results at the right of both. */
function DrawGenerate(layOut: (tabs: TabCommands) => void = LayOutParts): TabCommands {
    const tabs = new TabCommands();
    tabs.OpenPage(1, "RandomizerGenerate");
    render(TestPageArea(tabs));
    layOut(tabs);
    return tabs;
}

/**
 * Draws the Generate page, which learns that it has the size in rem. Its elements lie as in the small page at each
 * size.
 */
function DrawGenerateIn(width: number, height: number): TabCommands {
    const reportSize = AddAreaSizes();
    const tabs = DrawGenerate(LayOutSmallPage);
    reportSize(width, height);
    return tabs;
}

/** The panel with the results. */
function Results(): HTMLElement {
    return screen.getByRole("region", { name: "Results" });
}

/** The title of the panel with the results, by which the user drags it. */
function Title(): HTMLElement {
    return screen.getByRole("heading", { name: "Results" });
}

/** The press of the left button on the title of the results at the point, by which a drag of the panel starts. */
function PressOnTitle(at = _onTitle): PointerPlace {
    return { keys: "[MouseLeft>]", target: Title(), coords: at };
}

/** The button of the name. */
function ButtonOf(name: string): HTMLElement {
    return screen.getByRole("button", { name });
}

/** The menu that the button for moving the results names. */
function Menu(): HTMLElement {
    const menu = document.getElementById(ButtonOf("Move Results").getAttribute("popovertarget") ?? "");
    Assert.ok(menu);
    return menu;
}

/** Opens the menu that moves the results and returns its rows. */
function OpenMenu(): readonly HTMLElement[] {
    act(() => {
        Menu().togglePopover();
    });
    return within(Menu()).getAllByRole("menuitemradio");
}

/** The mouse at the height of the press on the title, at the distance from the left side of the window. */
function BesideTitle(left: number): PointerPlace {
    return { coords: { ..._onTitle, clientX: left } };
}

/** The highlighted area, or null while none shows. */
function DropArea(): HTMLElement | null {
    return document.querySelector<HTMLElement>(".drop-area");
}

AddLayout();
AddPopovers();
document.documentElement.style.setProperty("--least-target-size", "24px");
afterEach(() => {
    cleanup();
    mock.restoreAll();
});

await test("a drag of the header shows the place that the panel gets, and the release moves it there", async () => {
    const tabs = DrawGenerate();
    const before = ArrangementOf(tabs);
    const formerStyle = Results().getAttribute("style");
    const user = userEvent.setup();
    await user.pointer([PressOnTitle(), { coords: _leftOfMain }]);
    const shown = DropArea()?.getAttribute("style");
    Assert.ok(shown);
    Assert.notEqual(shown, formerStyle);
    Assert.equal(ArrangementOf(tabs), before);
    await user.pointer("[/MouseLeft]");
    Assert.deepEqual(ArrangementOf(tabs), MovePart(before, "Results", { Neighbor: "Main", Edge: "Left" }));
    Assert.equal(Results().getAttribute("style"), shown);
    Assert.equal(DropArea(), null);
});

await test("a release right after a move without the button moves the panel where the pointer came up", async () => {
    const tabs = DrawGenerate();
    const before = ArrangementOf(tabs);
    await userEvent.pointer(PressOnTitle());
    ReleaseAtOnce(Title(), _leftOfMain);
    Assert.deepEqual(ArrangementOf(tabs), MovePart(before, "Results", { Neighbor: "Main", Edge: "Left" }));
    Assert.equal(DropArea(), null);
});

await test("Escape, a window that loses the focus and a release outside the page leave the panel", async () => {
    const tabs = DrawGenerate();
    const before = ArrangementOf(tabs);
    const user = userEvent.setup();
    const ends: readonly (() => Promise<void>)[] = [
        () => user.keyboard("{Escape}"),
        () => {
            fireEvent.blur(window);
            return Promise.resolve();
        },
        () => user.pointer({ coords: { clientX: 500, clientY: 50 } }),
    ];

    for (const end of ends) {
        await user.pointer([PressOnTitle(), { coords: _leftOfMain }]);
        Assert.ok(DropArea());
        await end();
        Assert.equal(DropArea(), null);
        await user.pointer("[/MouseLeft]");
        Assert.equal(ArrangementOf(tabs), before);
    }
});

await test("a panel stays after a release near the press, and goes to the top edge further away", async () => {
    const tabs = DrawGenerate();
    const before = ArrangementOf(tabs);
    const user = userEvent.setup();

    for (const lefts of [[905], [924], [500, 895]]) {
        await user.pointer([PressOnTitle(), ...lefts.map(BesideTitle)]);
        Assert.ok(DropArea() === null);
        await user.pointer("[/MouseLeft]");
        Assert.equal(ArrangementOf(tabs), before);
    }

    await user.pointer([PressOnTitle(), BesideTitle(875)]);
    Assert.ok(DropArea());
    await user.pointer("[/MouseLeft]");
    Assert.deepEqual(ArrangementOf(tabs), MovePart(before, "Results", { Neighbor: null, Edge: "Top" }));
});

await test("a press on the header without a move changes nothing and leaves the focus", async () => {
    const tabs = DrawGenerate();
    const before = tabs.State.getState();
    ButtonOf("Hide Results").focus();
    await userEvent.click(Title());
    Assert.ok(HasFocus(ButtonOf("Hide Results")));
    Assert.equal(tabs.State.getState(), before);
});

await test("a press on a button in the header drags no panel", async () => {
    DrawGenerate();
    await userEvent.pointer([
        { keys: "[MouseLeft>]", target: ButtonOf("Hide Results"), coords: { clientX: 980, clientY: 110 } },
        { coords: _leftOfMain },
    ]);
    Assert.equal(DropArea(), null);
});

await test("the menu names each place, marks the present one and moves the panel", async () => {
    const tabs = DrawGenerate();
    const before = ArrangementOf(tabs);
    const rows = OpenMenu();
    Assert.equal(Menu().getAttribute("aria-label"), "Move Results");
    Assert.deepEqual(rows.map(row => row.lastChild?.textContent), [
        "Left edge", "Right edge", "Top edge", "Bottom edge", "Left of Generation status",
        "Right of Generation status", "Below Generation status", "Left of the main part", "Right of the main part",
    ]);
    Assert.equal(rows.filter(row => row.ariaChecked === "true").length, 1);
    Assert.equal(rows[1]?.ariaChecked, "true");
    Assert.ok(HasFocus(rows[1]));
    await userEvent.click(within(Menu()).getByText("Below Generation status"));
    Assert.equal(IsOpen(Menu()), false);
    Assert.deepEqual(ArrangementOf(tabs),
        MovePart(before, "Results", { Neighbor: "GenerationStatus", Edge: "Bottom" }));
});

await test("the row of the present place changes nothing", async () => {
    const tabs = DrawGenerate();
    const before = tabs.State.getState();
    OpenMenu();
    await userEvent.click(within(Menu()).getByText("Right edge"));
    Assert.equal(tabs.State.getState(), before);
});

await test("the shown place has the least size of a panel and leaves out the border beside it", async () => {
    DrawGenerateIn(60, 40);
    const user = userEvent.setup();
    await user.pointer([PressOnTitle(_onSmallTitle), { coords: _smallLeftEdge }]);
    const shown = DropArea()?.getAttribute("style");
    Assert.ok(shown);
    await user.pointer("[/MouseLeft]");
    Assert.equal(Results().getAttribute("style"), shown);
    Assert.equal(screen.getByRole("separator", { name: "Results" }).getAttribute("aria-valuenow"), "33");
});

await test("in a small page a drag moves no strip, and an open panel goes to its strip as shown", async () => {
    const tabs = DrawGenerateIn(30, 40);
    const before = ArrangementOf(tabs);
    const user = userEvent.setup();
    await user.pointer([
        { keys: "[MouseLeft>]", target: ButtonOf("Results"), coords: { clientX: 470, clientY: 400 } },
        { coords: _smallLeftEdge },
    ]);
    Assert.equal(DropArea(), null);
    await user.pointer({ keys: "[/MouseLeft]", target: document.body });
    Assert.equal(ArrangementOf(tabs), before);
    await user.click(ButtonOf("Results"));
    await user.pointer([PressOnTitle(_onSmallTitle), { coords: _smallLeftEdge }]);
    const shown = DropArea()?.getAttribute("style");
    Assert.ok(shown);
    await user.pointer("[/MouseLeft]");
    Assert.deepEqual(ArrangementOf(tabs), MovePart(before, "Results", { Neighbor: null, Edge: "Left" }));
    Assert.equal(screen.queryByRole("region", { name: "Results" }), null);
    Assert.equal(ButtonOf("Results").getAttribute("style"), shown);
});

await test("in a small page the menu of an open panel offers each place and leaves the panel open", async () => {
    const tabs = DrawGenerateIn(30, 40);
    const before = ArrangementOf(tabs);
    await userEvent.click(ButtonOf("Results"));
    Assert.equal(OpenMenu().length, 9);
    await userEvent.click(within(Menu()).getByText("Left edge"));
    Assert.deepEqual(ArrangementOf(tabs), MovePart(before, "Results", { Neighbor: null, Edge: "Left" }));
    Assert.ok(Results());
    Assert.ok(ButtonOf("Generation status"));
});

await test("a panel stays open when its move by the menu leaves the page too small for all parts", async () => {
    DrawGenerateIn(50, 25);
    Assert.equal(screen.queryByRole("button", { name: "Generation status" }), null);
    OpenMenu();
    await userEvent.click(within(Menu()).getByText("Below Generation status"));
    Assert.ok(Results());
    Assert.ok(ButtonOf("Generation status"));
});