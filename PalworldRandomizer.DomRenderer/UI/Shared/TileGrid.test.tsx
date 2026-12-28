import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { HasFocus } from "./TestFocus.ts";
import { AddLayout } from "./TestLayout.ts";
import { TileGrid } from "./TileGrid.tsx";

/** The names of the tiles, which stand in lines of three. */
const _names: readonly string[] = ["A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2"];

/** What the grid of the tests shows. */
interface ITilesProperties {
    /** The names of the tiles that are disabled. */
    readonly Disabled?: readonly string[];
}

/** A grid of buttons. */
function Tiles({ Disabled: disabled = [] }: ITilesProperties): ReactNode {
    return <TileGrid>
        {_names.map(name => <li key={name}>
            <button type="button" disabled={disabled.includes(name)}>{name}</button>
        </li>)}
    </TileGrid>;
}

/** The button of the name. */
function Tile(name: string): HTMLElement {
    return screen.getByRole("button", { name });
}

/** Whether the element that has the focus takes the key press for itself, so that the browser does not scroll. */
function Takes(key: string, modifiers: KeyboardEventInit = {}): boolean {
    const press: KeyboardEventInit = { ...modifiers, key };
    return !fireEvent.keyDown(document.activeElement ?? document.body, press);
}

/** Requires each key to move the focus to the tile of the name. */
function RequireMoves(moves: readonly (readonly [string, string])[]): void {
    moves.forEach(([key, name]) => {
        Assert.ok(Takes(key), `${key} to ${name}`);
        Assert.ok(HasFocus(Tile(name)), `${key} to ${name}`);
    });
}

/** Lays the tiles out by the letter of their line, and returns the calls that scroll to an element. */
function LayOut() {
    const scroll = mock.fn();
    Object.defineProperty(Element.prototype, "scrollIntoView", { value: scroll, configurable: true, writable: true });
    mock.method(Element.prototype, "getBoundingClientRect", function Place(this: Element) {
        return new DOMRect(0, this.textContent.codePointAt(0), 10, 1);
    });
    return scroll;
}

AddLayout();
afterEach(() => {
    cleanup();
    mock.restoreAll();
});

await test("the arrow keys go to the tile beside, above and below, and the page shows it", () => {
    const scroll = LayOut();
    render(<Tiles />);
    Tile("A1").focus();
    RequireMoves([["ArrowRight", "A2"], ["ArrowDown", "B2"], ["ArrowDown", "C2"], ["ArrowLeft", "C1"],
        ["ArrowLeft", "B3"], ["ArrowUp", "A3"], ["ArrowRight", "B1"]]);
    Assert.ok(scroll.mock.calls.at(-1)?.this === Tile("B1"));
});

await test("a key past an edge, with a modifier key or without a direction stays with the browser", () => {
    LayOut();
    render(<Tiles />);
    Tile("A1").focus();
    Assert.deepEqual([Takes("ArrowUp"), Takes("ArrowLeft"), Takes("ArrowDown", { ctrlKey: true }), Takes("PageDown")],
        [false, false, false, false]);
    Assert.ok(HasFocus(Tile("A1")));
    Tile("C2").focus();
    Assert.deepEqual([Takes("ArrowDown"), Takes("ArrowRight")], [false, false]);
    Assert.ok(HasFocus(Tile("C2")));
});

await test("the keys pass over a disabled tile", () => {
    LayOut();
    render(<Tiles Disabled={["A2", "B1", "C2"]} />);
    Tile("A1").focus();
    RequireMoves([["ArrowRight", "A3"], ["ArrowLeft", "A1"], ["ArrowDown", "C1"], ["ArrowUp", "A1"]]);
    Tile("C1").focus();
    Assert.equal(Takes("ArrowRight"), false);
});

await test("the page shows a tile that the Tab key reaches, but stays when another tab gives the focus back", () => {
    const scroll = LayOut();
    render(<Tiles />);
    const presses: readonly KeyboardEventInit[] = [{ key: "Enter" }, { key: "Tab", ctrlKey: true }, { key: "Tab" }];
    const counts = presses.map(press => {
        fireEvent.keyUp(Tile("A2"), press);
        return scroll.mock.callCount();
    });
    Assert.deepEqual(counts, [0, 0, 1]);
});