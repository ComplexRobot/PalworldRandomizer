import type { Edge } from "../../../../PalworldRandomizer.DomRenderer/UI/Docking/Edge.ts";
import type { IPoint } from "../../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";
import { IsNear, Overlap } from "./Boxes.ts";
import { Button, Need, Page, Row, Shown, TextOf } from "./Looks.ts";
import { Numbers } from "./Numbers.ts";
import type { TestApp } from "./TestApp.ts";
import { Words } from "./Texts.ts";
import { Rest } from "./Waiting.ts";

/** The height of the space that Fill puts into each part, in pixels, which is more than any window has. */
const _spaceHeight = 2_000;

/** How far Use scrolls the first part, in pixels. Each part after it is one pixel further. */
const _usedPlace = 30;

/** The selector of a text box that Fill put into a part. */
const _filled = "input[data-filled]";

/** How far inside an edge of the parts a test drops a panel, which then docks there, in pixels. */
const _dropReach = 8;

/** How far a press of an arrow key moves a border, in pixels. */
export const KeyStep = 16;

/** The part of the name in the page in use: Main, or the name of a panel, which can be hidden to its strip. */
export function Part(name: string): HTMLElement {
    return Need(`[data-part="${name}"]`, Page());
}

/** The box of the part of the name. */
export function BoxOf(name: string): DOMRect {
    return Part(name).getBoundingClientRect();
}

/** The width of the part of the name in whole pixels. */
export function WidthOf(name: string): number {
    return Math.round(BoxOf(name).width);
}

/** The box of all parts of the page in use. */
export function PartsBox(): DOMRect {
    return Need(".docked-parts", Page()).getBoundingClientRect();
}

/** A look for the place just inside the edge of the parts of the page in use, in the middle of that edge. */
export function PartsEdge(edge: Edge): () => IPoint {
    return () => {
        const { left, right, top, bottom, width, height } = PartsBox();
        const [across, down] = [Math.round(left + width / 2), Math.round(top + height / 2)];
        const places = {
            Left: { Left: Math.round(left) + _dropReach, Top: down },
            Right: { Left: Math.round(right) - _dropReach, Top: down },
            Top: { Left: across, Top: Math.round(top) + _dropReach },
            Bottom: { Left: across, Top: Math.round(bottom) - _dropReach },
        };
        return places[edge];
    };
}

/** The panels that show their strips alone, by their names. */
export function Strips(): string {
    return Shown(".panel-strip", Page()).map(strip => strip.dataset.part ?? TextOf(strip)).sort().join(" ");
}

/** A look for the strip of the panel. */
export function StripOf(name: string): () => HTMLElement | null {
    return () => Shown(".panel-strip", Page()).find(strip => TextOf(strip) === Words(`${name}PanelName`)) ?? null;
}

/** A look for the button that hides the panel. */
export function HideButton(name: string): () => HTMLElement | null {
    return Button("HidePanelButtonName", Words(`${name}PanelName`));
}

/** A look for the button that opens the menu for the places of the panel. */
export function MoveButton(name: string): () => HTMLElement | null {
    return Button("MovePanelButtonName", Words(`${name}PanelName`));
}

/** A look for the header by which the user drags the panel, also on a page that is not in use. */
export function Handle(name: string): () => HTMLElement | null {
    return () => Shown(".panel-handle").find(handle => TextOf(handle) === Words(`${name}PanelName`)) ?? null;
}

/** The text of the part of the name in the menu for the places. */
function NameInMenu(name: string): string {
    return name === "Main" ? Words("MainPartName") : Words(`${name}PanelName`);
}

/** The text of the row that puts a panel at the edge, or at that side of the part. */
export function PlaceText(edge: Edge, neighbor: string | null): string {
    return neighbor === null ? Words(`${edge}EdgeRowName`) : Words(`${edge}SideRowName`, NameInMenu(neighbor));
}

/** A look for the row of the open menu that puts the panel at the edge, or at that side of the part. */
export function PlaceRow(edge: Edge, neighbor: string | null): () => HTMLElement | null {
    return Row(PlaceText(edge, neighbor));
}

/**
 * Whether the part lies along the whole edge of the page, or along the whole side of the neighbor, with nothing but
 * borders between them. Gives both boxes as a text when it does not.
 */
export function Stands(name: string, edge: Edge, neighbor: string | null): boolean | string {
    const box = BoxOf(name);
    const other = neighbor === null ? PartsBox() : BoxOf(neighbor);
    const isAcross = edge === "Left" || edge === "Right";
    const gaps = { Left: other.left - box.right, Right: box.left - other.right, Top: other.top - box.bottom,
        Bottom: box.top - other.bottom };
    const ends = { Left: box.left - other.left, Right: other.right - box.right, Top: box.top - other.top,
        Bottom: other.bottom - box.bottom };
    const border = Number.parseFloat(getComputedStyle(document.documentElement)
        .getPropertyValue("--docked-border-width"));

    /** Whether nothing or only a border fits into the gap. */
    function IsClosed(gap: number): boolean {
        return IsNear(gap, 0) || IsNear(gap, border);
    }

    const isAlong = (isAcross ? [box.top - other.top, box.bottom - other.bottom]
        : [box.left - other.left, box.right - other.right])
        .every(distance => IsClosed(Math.abs(distance)));
    const isBeside = IsClosed(neighbor === null ? ends[edge] : gaps[edge]);
    return isAlong && isBeside || `${name} at ${JSON.stringify(box)}, ${neighbor ?? "the page"} at ${
        JSON.stringify(other)}`;
}

/** The elements that scroll the parts of the page in use, the hidden ones too, in the order of the document. */
export function Scrollers(): readonly HTMLElement[] {
    return [...Page().querySelectorAll<HTMLElement>(".docked-part, .panel-body")];
}

/** A look for the text box that Fill put into the part at the place. */
export function BoxIn(place: number): () => HTMLInputElement | null {
    return () => Scrollers()[place]?.querySelector<HTMLInputElement>(_filled) ?? null;
}

/** Puts a text box, a high space and a button into each of the elements, so that the user has something to do there. */
export function Fill(elements: readonly HTMLElement[]): void {
    elements.forEach((element, place) => {
        const box = document.createElement("input");
        const space = document.createElement("div");
        const end = document.createElement("button");
        box.ariaLabel = `Text ${String(place)}`;
        box.dataset.filled = "";
        space.style.height = `${String(_spaceHeight)}px`;
        end.textContent = `End ${String(place)}`;
        [box, end].forEach(control => {
            control.style.cssText = "display: block; width: 6rem; height: 2rem;";
        });
        (element.querySelector(".main-part") ?? element).append(box, space, end);
    });
}

/**
 * Types into the text box of each element, marks a part of the text and scrolls the element. Settles once the app got
 * the events of the scrolling, by which it notes the places.
 */
export async function Use(elements: readonly HTMLElement[]): Promise<void> {
    elements.forEach((element, place) => {
        const box = element.querySelector<HTMLInputElement>(_filled);

        if (box !== null) {
            box.value = `typed ${String(place)}`;
            box.setSelectionRange(1, 3);
        }

        element.scrollTop = _usedPlace + place;
    });
    await Rest();
}

/** The text and the marked part in the box of each element after Fill, also of a hidden one. */
function Entries(elements: readonly HTMLElement[]): string {
    return elements.map(element => {
        const box = element.querySelector<HTMLInputElement>(_filled);
        return `${box?.value ?? "no box"} ${String(box?.selectionStart)}-${String(box?.selectionEnd)}`;
    }).join(" | ");
}

/** Fails unless each element still has the entry that Use left in it, which has to be at the same place as a detail. */
export async function CheckContents(app: TestApp, elements = Scrollers()): Promise<void> {
    const places = Numbers(elements.length);
    await app.Step("the entries stay", null,
        [() => Entries(elements), places.map(place => `typed ${String(place)} 1-3`).join(" | ")]);
    await app.Detail("each part stays at its place", null,
        [() => elements.map(element => Math.round(element.scrollTop)).join(" "),
            places.map(place => _usedPlace + place).join(" ")]);
}

/** The borders that show, those between the pages and those between the parts of a page. */
export function Borders(): readonly HTMLElement[] {
    return Shown(".docked-border");
}

/** The border between two pages. */
export function PageBorder(): HTMLElement {
    return Need(".page-area > .docked-borders > .docked-border");
}

/** A look for the border of the page in use that has the name of the part before it. */
export function BorderAfter(name: string): () => HTMLElement | null {
    return () => Shown(".docked-border", Page()).find(border => border.ariaLabel === NameInMenu(name)) ?? null;
}

/** What a screen reader needs of each border beside its role: its name, its direction and its position. */
export function ToldBorders(borders = Borders()): string {
    return borders.map(border => [border.ariaLabel, border.ariaOrientation, border.ariaValueNow, "of",
        border.ariaValueMin, border.ariaValueMax].join(" ")).join(" | ");
}

/** The number of the shown pages, main parts and panels that lie under a border. */
export function CoveredParts(): number {
    const lines = Borders().map(border => border.getBoundingClientRect());
    return [...Shown(".docked-part"), ...Shown(".docked-panel")].map(part => part.getBoundingClientRect())
        .filter(part => lines.some(line => Overlap(part, line))).length;
}

/** The titles of the strips that do not show whole. */
export function CutStrips(): string {
    return Shown(".panel-strip-title", Page()).filter(title => title.scrollWidth > title.clientWidth + 1
        || title.scrollHeight > title.clientHeight + 1).map(TextOf).join(", ");
}