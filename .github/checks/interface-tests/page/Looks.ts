import type { IPoint } from "../../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";
import {
    CloseElementId, PlusElementId, TabElementId, UndoElementId,
} from "../../../../PalworldRandomizer.DomRenderer/UI/Tabs/TabElementId.ts";
import { Words } from "./Texts.ts";

/** The selector of what a user can operate. */
export const Controls = "button, a, input, select, textarea, summary, [role=tab], [role=separator]";

/** The selector of the place of the page in use. */
const _placeInUse = ".page-place[data-in-use=true]";

/** The mark of each edge in the text of the strip. */
const _edgeMarks: Readonly<Record<string, string>> = { Left: "<", Right: ">", Top: "^", Bottom: "v" };

/** How far inside an edge of the pages a test drops a tab, which then docks there, in pixels. */
const _dropReach = 15;

/** How far inside an end of a tab a test drops another one, in pixels. */
const _tabReach = 4;

/** Whether the user can see the element. */
export function IsShown(element: Element): boolean {
    return element.checkVisibility({ visibilityProperty: true, opacityProperty: false });
}

/** The elements that the selector finds and the user can see. */
export function Shown(selector: string, root: ParentNode = document): readonly HTMLElement[] {
    return [...root.querySelectorAll<HTMLElement>(selector)].filter(IsShown);
}

/** Those of these elements that are of the kind. */
export function ShownAs<Kind extends HTMLElement>(kind: new () => Kind, selector: string,
    root: ParentNode = document): readonly Kind[] {
    return Shown(selector, root).filter((element): element is Kind => element instanceof kind);
}

/** A look for the first element that the selector finds and the user can see. */
export function One(selector: string): () => HTMLElement | null {
    return () => Shown(selector)[0] ?? null;
}

/** The first element that the selector finds and the user can see. Fails when the page has none. */
export function Need(selector: string, root: ParentNode = document): HTMLElement {
    const [found] = Shown(selector, root);

    if (found === undefined) {
        throw new Error(`The page shows no ${selector}`);
    }

    return found;
}

/** The first of these elements, which has to be of the kind. Fails when the page has none. */
export function NeedAs<Kind extends HTMLElement>(kind: new () => Kind, selector: string,
    root: ParentNode = document): Kind {
    const found = Need(selector, root);

    if (!(found instanceof kind)) {
        throw new Error(`The page shows ${selector} as another kind of element than ${kind.name}`);
    }

    return found;
}

/** A look for the number of elements that the selector finds and the user can see. */
export function Count(selector: string): () => number {
    return () => Shown(selector).length;
}

/** The place of the page in use. */
export function PlaceInUse(): HTMLElement {
    return Need(_placeInUse);
}

/** The page in use. */
export function Page(): HTMLElement {
    return Need(`${_placeInUse} > .page`);
}

/** A look for the first element that the selector finds in the page in use. */
export function InPage(selector: string): () => HTMLElement | null {
    return () => Shown(selector, Page())[0] ?? null;
}

/** The text of the element in single spaces, without the symbols of the symbol font, which no reader reads. */
export function TextOf(element: Element | null | undefined): string {
    return (element?.textContent ?? "").replaceAll(/[\uE000-\uF8FF]/g, "").replaceAll(/\s+/g, " ").trim();
}

/** Whether the element is a box with a value. */
function IsBox(element: Element): element is HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement {
    return element instanceof HTMLInputElement || element instanceof HTMLSelectElement
        || element instanceof HTMLTextAreaElement;
}

/** The name of a control of the app: its label, or else its text. */
export function NameOf(element: Element): string {
    const ids = element.getAttribute("aria-labelledby")?.split(" ");
    const labels = IsBox(element) ? [...element.labels ?? []] : [];
    const label = ids?.map(id => TextOf(document.getElementById(id))).join(" ") ?? element.getAttribute("aria-label")
        ?? labels.map(TextOf).join(" ");
    return label === "" ? TextOf(element) : label.replaceAll(/\s+/g, " ").trim();
}

/** A look for the control with the name. */
export function Named(name: string, selector = Controls): () => HTMLElement | null {
    return () => Shown(selector).find(control => NameOf(control) === name) ?? null;
}

/** A look for the button whose name is the text, with the value in its gap. */
export function Button(textName: string, value?: string): () => HTMLElement | null {
    return Named(Words(textName, value), "button, summary, a");
}

/** A look for the button of the New Tab page that opens the page. */
export function PageButton(name: string): () => HTMLElement | null {
    return () => Shown(".page-button", Page())
        .find(button => TextOf(button).startsWith(Words(`${name}PageName`))) ?? null;
}

/** The text of a row of a menu or a list, without its key and its mark. */
function RowText(row: Element): string {
    return [...row.childNodes].filter(node => !(node instanceof Element && node.matches(".pop-up-hint, .pop-up-mark")))
        .map(node => node.textContent ?? "").join("").trim();
}

/** A look for the row of the open menu or list with the text. */
export function Row(text: string): () => HTMLElement | null {
    return () => Shown(".pop-up .pop-up-row").find(row => RowText(row) === text) ?? null;
}

/** A look for the row of the open menu whose name is the text, with the value in its gap. */
export function MenuRow(textName: string, value?: string): () => HTMLElement | null {
    return Row(Words(textName, value));
}

/** The rows of the open menu or list, with - before one that is switched off and * before the chosen one. */
export function Rows(): string {
    return Shown(".pop-up .pop-up-row").map(row => [row.getAttribute("aria-disabled") === "true" ? "-" : "",
        row.getAttribute("aria-checked") === "true" ? "*" : "", RowText(row)].join("")).join(" | ");
}

/** The names of rows as Rows gives them, from the names of their texts without the word Name at their ends. */
export function RowList(names: string): string {
    return names.split(" ").map(name => {
        const [, mark = "", text = ""] = /^([-*]?)(.+)$/.exec(name) ?? [];
        return `${mark}${Words(`${text}Name`)}`;
    }).join(" | ");
}

/** The entry of the strip as a short text. */
function EntryText(entry: Element): string {
    const tab = entry.querySelector("[role=tab]");

    if (tab === null) {
        const undo = entry.querySelector("[id^=undo-tab-]");
        return undo === null ? "" : `x${undo.id.slice("undo-tab-".length)}`;
    }

    const edge = entry.querySelector<HTMLElement>(".docked-mark")?.dataset.edge ?? "";
    const isSelected = tab.getAttribute("aria-selected") === "true";
    return `${tab.id.slice("tab-".length)}${_edgeMarks[edge] ?? ""}${isSelected ? "*" : ""}`;
}

/**
 * The strip as a text: the numbers of the tabs with * behind the selected one and <, >, ^ or v behind one that is
 * docked at that edge, and x with the number for the Undo of a closed one.
 */
export function Strip(): string {
    return [...document.querySelectorAll(".strip-entry")].map(EntryText).filter(text => text !== "").join(" ");
}

/** A look for the tab of the number. */
export function Tab(id: number): () => HTMLElement | null {
    return One(`#${TabElementId(id)}`);
}

/** A look for the close button of the tab of the number. */
export function CloseOf(id: number): () => HTMLElement | null {
    return One(`#${CloseElementId(id)}`);
}

/** A look for the Undo item of the closed tab of the number. */
export function UndoOf(id: number): () => HTMLElement | null {
    return One(`#${UndoElementId(id)}`);
}

/** The plus. */
export function Plus(): HTMLElement {
    return Need(`#${PlusElementId}`);
}

/** The place in the strip right behind the plus, where the strip is empty. */
export function EmptyStrip(): IPoint {
    const { right, top, height } = Plus().getBoundingClientRect();
    return { Left: Math.round(right + 60), Top: Math.round(top + height / 2) };
}

/** The place at that distance from the left of the window, in the middle of the height of the box. */
function PlaceIn({ top, height }: DOMRect, left: number): IPoint {
    return { Left: Math.round(left), Top: Math.round(top + height / 2) };
}

/** A look for the place just inside the end of the tab, over which a dragged tab goes behind it. */
export function EndOf(id: number): () => IPoint {
    return () => {
        const box = Need(`#${TabElementId(id)}`).getBoundingClientRect();
        return PlaceIn(box, box.right - _tabReach);
    };
}

/** A look for the place just inside the start of the tab, over which a dragged tab goes before it. */
export function StartOf(id: number): () => IPoint {
    return () => {
        const box = Need(`#${TabElementId(id)}`).getBoundingClientRect();
        return PlaceIn(box, box.left + _tabReach);
    };
}

/** The id of what has the focus, "page" or "part" for a page or a part of it, or else its name. */
export function Focus(): string {
    const element = document.activeElement;

    if (element === null || element === document.body) {
        return "nothing";
    }

    if (/^(?:tab|close-tab|undo-tab|new-tab)/.test(element.id)) {
        return element.id;
    }

    return element.matches(".page") ? "page" : element.matches(".docked-part") ? "part" : NameOf(element);
}

/** Whether a line shows which element has the focus. */
export function HasRing(): boolean {
    const { outlineStyle: style, outlineWidth: width } = getComputedStyle(document.activeElement ?? document.body);
    return document.activeElement?.matches(":focus-visible") === true && style !== "none"
        && Number.parseFloat(width) > 0;
}

/** The shown elements with their places in tenths of the root, as in "name:left,top,width,height". */
function PlacesIn(root: Element, selector: string, nameOf: (element: Element) => string): string {
    const frame = root.getBoundingClientRect();
    return Shown(selector, root).map(element => ({ Element: element, Box: element.getBoundingClientRect() }))
        .filter(({ Box: box }) => box.width > 0 && box.height > 0)
        .map(({ Element: element, Box: box }) => {
            const parts = [(box.left - frame.left) / frame.width, (box.top - frame.top) / frame.height,
                box.width / frame.width, box.height / frame.height];
            return `${nameOf(element)}:${parts.map(part => Math.round(part * 10)).join(",")}`;
        }).sort().join(" ");
}

/** The shown pages by the numbers of their tabs, with their places in tenths of the room for pages. */
export function Pages(): string {
    return PlacesIn(Need(".page-area"), ".page-place", place => {
        const page = [...place.children].find(IsShown);
        return page?.getAttribute("aria-labelledby")?.slice("tab-".length) ?? "?";
    });
}

/** The name of a part of a page: main, the title of a panel, or [title] for a panel that is hidden to a strip. */
function PartName(part: Element): string {
    if (part.matches(".docked-part")) {
        return "main";
    }

    return part.matches(".panel-strip") ? `[${TextOf(part)}]` : TextOf(part.querySelector(".panel-title"));
}

/** The parts of the page in use with their places in tenths of the page. */
export function Parts(): string {
    return PlacesIn(Need(".docked-parts", Page()), ".docked-part, .docked-panel, .panel-strip", PartName);
}

/** The place at the edge or in the middle of the room for the pages. */
export function At(edge: "Left" | "Right" | "Top" | "Bottom" | "Middle"): IPoint {
    const { left, right, top, bottom } = Need(".page-area").getBoundingClientRect();
    const middle = { Left: Math.round((left + right) / 2), Top: Math.round((top + bottom) / 2) };
    const places = {
        Left: { Left: Math.round(left) + _dropReach, Top: middle.Top },
        Right: { Left: Math.round(right) - _dropReach, Top: middle.Top },
        Top: { Left: middle.Left, Top: Math.round(top) + _dropReach },
        Bottom: { Left: middle.Left, Top: Math.round(bottom) - _dropReach },
        Middle: middle,
    };
    return places[edge];
}

/** The titles of the tabs that show cut off. */
export function CutTitles(): string {
    return Shown(".tab-title").filter(title => title.scrollWidth > title.clientWidth + 1)
        .map(title => title.textContent).join(", ");
}

/** The numbers of the tabs with a line at their top, which marks the selected one, also in a contrast theme. */
export function LinedTabs(): string {
    return Shown("[role=tab]").filter(tab => {
        const { borderTopWidth: width, boxShadow: shadow } = getComputedStyle(tab);
        return Number.parseFloat(width) > 0 || shadow !== "none";
    }).map(tab => tab.id.slice("tab-".length)).join(" ");
}

/** The titles of the shown toasts. */
export function Toasts(): string {
    return Shown(".toast").map(toast => TextOf(toast.querySelector(".toast-title") ?? toast)).join(" | ");
}

/** The text in the box that the selector finds in the page in use. */
export function ValueOf(selector: string): () => string {
    return () => {
        const box = Need(selector, Page());

        if (!IsBox(box)) {
            throw new Error(`The page shows ${selector} as another kind of element than a box.`);
        }

        return box.value;
    };
}

/** The category in use of the page in use. */
export function Category(): string {
    return TextOf(Page().querySelector(".category[aria-current=true]"));
}

/** The part of the page in use that scrolls its text. */
export function Main(): HTMLElement {
    return Need(".docked-part", Page());
}

/** Whether the element scrolled to its end, which an engine can round by a pixel. */
export function IsAtEnd({ scrollTop, scrollHeight, clientHeight }: Element): boolean {
    return scrollTop >= scrollHeight - clientHeight - 1;
}

/** How far the part of the page scrolled, in pixels. */
export function ScrollPlace(): number {
    return Math.round(Main().scrollTop);
}