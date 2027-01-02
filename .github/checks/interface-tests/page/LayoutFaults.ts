import { Overlap } from "./Boxes.ts";
import { FaultText } from "./FaultText.ts";
import { IsShown, NameOf, Need, Page, Shown, ShownAs } from "./Looks.ts";

/** The pixels by which a part can pass another one, since an engine rounds them. */
const _tolerance = 1;

/** The digits after the decimal point that the longest entry of a number box has. */
const _longestFraction = ".9999";

/** The edges of a box. */
type Edges = Pick<DOMRect, "left" | "top" | "right" | "bottom">;

/** The texts in the element that the user can see. */
export function TextsOf(root: Element): readonly Text[] {
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const texts: Text[] = [];

    for (let node = walk.nextNode(); node !== null; node = walk.nextNode()) {
        if (node instanceof Text && node.data.trim() !== "" && node.parentElement !== null
            && IsShown(node.parentElement)) {
            texts.push(node);
        }
    }

    return texts;
}

/** The boxes of the lines of the text from the letter at the place on. */
export function LinesOf(text: Text, start = 0): readonly DOMRect[] {
    const range = document.createRange();
    range.setStart(text, start);
    range.setEnd(text, text.length);
    return [...range.getClientRects()].filter(line => line.width > 0);
}

/** The whole box of the text. */
function BoxOfText(text: Text): DOMRect {
    const range = document.createRange();
    range.selectNodeContents(text);
    return range.getBoundingClientRect();
}

/** Whether the box passes a side of the area. */
function LeavesAcross(box: Edges, area: Edges): boolean {
    return box.left < area.left - _tolerance || box.right > area.right + _tolerance;
}

/** Whether the box passes the top or the bottom of the area. */
function LeavesDown(box: Edges, area: Edges): boolean {
    return box.top < area.top - _tolerance || box.bottom > area.bottom + _tolerance;
}

/** Whether the user cannot see the box in the element whole, even by scrolling up and down. */
function IsCut(owner: Element, box: DOMRect): boolean {
    const button = owner.closest("button")?.getBoundingClientRect();
    let scrolls = false;

    if (button !== undefined && (LeavesAcross(box, button) || LeavesDown(box, button))) {
        return true;
    }

    for (let part: Element | null = owner; part !== null; part = part.parentElement) {
        const { overflowX, overflowY } = getComputedStyle(part);
        const area = part.getBoundingClientRect();
        scrolls ||= overflowY === "auto";

        if (overflowX !== "visible" && LeavesAcross(box, area)
            || !scrolls && overflowY !== "visible" && LeavesDown(box, area)) {
            return true;
        }

        if (part.matches(".pop-up")) {
            break;
        }
    }

    return LeavesAcross(box, { left: 0, right: innerWidth, top: 0, bottom: 0 });
}

/**
 * The texts and symbols that a part of the page cuts off. The titles of the tabs end in three dots, the browser breaks
 * the lines of a text box itself, and a dropdown shows its own text.
 */
function CutTexts(root: Element): readonly string[] {
    return TextsOf(root).filter(text => text.parentElement?.closest(".tab-title, textarea, select") === null
        && IsCut(text.parentElement, BoxOfText(text))).map(text => `cut off: ${text.data.slice(0, 50)}`);
}

/** The properties of a text that give its width. */
const _fontProperties: readonly string[] = ["font-family", "font-size", "font-weight", "font-variant-numeric",
    "letter-spacing"];

/** The width of the text in the font of the element, in pixels. */
function WidthIn(element: Element, text: string): number {
    const style = getComputedStyle(element);
    const probe = document.createElement("span");
    _fontProperties.forEach(name => {
        probe.style.setProperty(name, style.getPropertyValue(name));
    });
    probe.style.position = "absolute";
    probe.style.whiteSpace = "pre";
    probe.textContent = text;
    document.body.append(probe);
    const { width } = probe.getBoundingClientRect();
    probe.remove();
    return width;
}

/** The width that the element leaves its text, in pixels. */
function RoomIn(element: Element): number {
    const { borderLeftWidth, borderRightWidth, paddingLeft, paddingRight } = getComputedStyle(element);
    return [borderLeftWidth, borderRightWidth, paddingLeft, paddingRight].map(Number.parseFloat)
        .reduce((left, side) => left - side, element.getBoundingClientRect().width);
}

/** The number boxes and dropdowns that are too narrow for the longest text that they can show. */
function NarrowBoxes(root: Element): readonly string[] {
    const numbers = ShownAs(HTMLInputElement, ".number-box", root).map(box => ({
        Box: box, Texts: [box.value, `${box.ariaValueMax ?? ""}${box.inputMode === "decimal" ? _longestFraction : ""}`],
    }));
    const lists = ShownAs(HTMLSelectElement, "select", root)
        .map(box => ({ Box: box, Texts: [...box.options].map(option => option.text) }));
    return [...numbers, ...lists]
        .filter(({ Box: box, Texts: texts }) =>
            Math.max(...texts.map(text => WidthIn(box, text))) > RoomIn(box) + _tolerance)
        .map(({ Box: box }) => `too narrow: ${NameOf(box)}`);
}

/** The pairs of lines, controls and symbols that lie over each other. */
function Overlaps(root: Element): readonly string[] {
    const controls = Shown("input, select, .weight-bar, .open-symbol, .warning-button", root)
        .map(part => ({ Name: part.className, Box: part.getBoundingClientRect() }));
    const lines = TextsOf(root).filter(text => text.parentElement?.closest("select, textarea") === null)
        .flatMap(text => LinesOf(text).map(box => ({ Name: text.data.slice(0, 40), Box: box })));
    const parts = [...controls, ...lines].sort((first, second) => first.Box.top - second.Box.top);
    return parts.flatMap(({ Name: name, Box: box }, place) => {
        // The parts stand in the order of their tops, so none from the first one below this on can lie over it.
        const end = parts.findIndex((other, index) => index > place && other.Box.top > box.bottom - _tolerance);
        return parts.slice(place + 1, end === -1 ? parts.length : end).filter(other => Overlap(box, other.Box))
            .map(other => `over each other: ${name} and ${other.Name}`);
    });
}

/** The rows whose controls stand neither right of the texts, at the end of the row, nor below them. */
function StrayControls(root: Element): readonly string[] {
    return Shown(".setting-row", root).filter(row => {
        const [texts, controls] = [row.firstElementChild, row.querySelector(":scope > .setting-control")]
            .map(part => part?.getBoundingClientRect());

        if (texts === undefined || controls === undefined) {
            return false;
        }

        const isRight = controls.left >= texts.right - _tolerance && controls.top < texts.bottom
            && Math.abs(controls.right - row.getBoundingClientRect().right) <= _tolerance;
        return !isRight && controls.top < texts.bottom - _tolerance;
    }).map(row => `controls at no place: ${row.querySelector(".setting-label")?.textContent ?? ""}`);
}

/** The switches that stand in the line of one number while another number of their row stands in another line. */
function StraySwitches(root: Element): readonly string[] {
    return Shown(".setting-control", root).flatMap(controls => {
        const numbers = Shown(".number-box", controls).map(number => number.getBoundingClientRect());
        return Shown(".switch", controls).filter(control => {
            const { top, bottom } = control.getBoundingClientRect();
            const beside = numbers.filter(number => number.top < bottom && number.bottom > top).length;
            return beside > 0 && beside < numbers.length;
        }).map(control => `beside one of its numbers: ${NameOf(control)}`);
    });
}

/** The parts around and in the page in use that would scroll sideways. */
function WideParts(): readonly string[] {
    return [document.documentElement, Need(".window"), Need(".content"), Page(),
        ...Shown(".docked-part, .main-part, .main-part *", Page())]
        .filter(part => !part.matches("input, select, option") && part.scrollWidth > part.clientWidth + _tolerance
            && getComputedStyle(part).display !== "inline")
        .map(part => `wider than its place: ${part.className || part.localName}`);
}

/** What is wrong with the layout of the page in use: texts that are cut, too little room, and parts over others. */
export function LayoutFaults(): string {
    const root = Page();
    return FaultText([...CutTexts(root), ...NarrowBoxes(root), ...Overlaps(root), ...StrayControls(root),
        ...StraySwitches(root), ...WideParts()]);
}

/** The texts that a part of the whole window cuts off, an open list and the messages among them. */
export function WindowCuts(): string {
    return FaultText(CutTexts(Need("#app")));
}