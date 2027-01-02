import { FaultText } from "./FaultText.ts";
import { IsShown, NameOf, Need } from "./Looks.ts";

/** The least width and height of what a finger hits in pixels, by success criterion 2.5.8 of WCAG 2.2. */
const _leastTarget = 24;

/** The parts that can scroll. */
const _scrollers = ".window, .page, .docked-part, .panel-body, .pop-up";

/** Whether a tap at the place hits the target, or the X that lies over the tab. */
function Takes(control: Element, target: Element, left: number, top: number): boolean {
    const hit = document.elementFromPoint(left, top);
    return target.contains(hit) || hit?.closest(".close-tab")?.previousElementSibling === control;
}

/**
 * Scrolls to the control as a user can, up and down alone. Gives whether a script would also scroll sideways to it,
 * which no part of the app lets a user do.
 */
function ScrollTo(control: HTMLElement): boolean {
    const places: (readonly [Element, number])[] = [];

    for (let part = control.parentElement; part !== null; part = part.parentElement) {
        places.push([part, part.scrollLeft]);
    }

    control.scrollIntoView({ block: "nearest" });
    const moved = places.filter(([part, left]) => part.scrollLeft !== left);
    moved.forEach(([part, left]) => {
        part.scrollLeft = left;
    });
    return moved.length > 0;
}

/** What a tap on the control can hit: the whole description around a button for it, or the control. */
function TargetOf(control: HTMLElement): Element {
    return control.closest(".long-description") ?? control;
}

/** What keeps a finger from the control once the page scrolled to it. */
function ReachFaults(control: HTMLElement): readonly string[] {
    const target = TargetOf(control);
    const isBeside = ScrollTo(control);
    const { left, top, right, bottom, width, height } = control.getBoundingClientRect();
    const [middle, center] = [(left + right) / 2, (top + bottom) / 2];
    const title = (control.querySelector(".panel-strip-title") ?? control).getBoundingClientRect();
    const isInside = Math.min(title.left, title.top, innerWidth - title.right, innerHeight - title.bottom) > -1;
    const isFree = control.matches(":disabled") || Takes(control, target, middle, center)
        && [left + width / 4, right - width / 4].every(across => [top + height / 4, bottom - height / 4]
            .every(down => Takes(control, target, across, down)));
    return Object.entries({ "beside what shows": isBeside, "outside of the screen": !isInside, covered: !isFree })
        .filter(([, isFault]) => isFault).map(([fault]) => fault);
}

/** Whether the control, once the page scrolled to it, is too small for a finger and has no free room around it. */
function SizeFaults(control: HTMLElement): readonly string[] {
    const target = TargetOf(control);
    ScrollTo(control);
    const { left, top, right, bottom } = control.getBoundingClientRect();
    const size = target.getBoundingClientRect();
    const [middle, center] = [(left + right) / 2, (top + bottom) / 2];
    const isLarge = Math.min(size.width, size.height) >= _leastTarget || [-_leastTarget / 2, _leastTarget / 2]
        .every(distance => Takes(control, target, middle + distance, center)
            && Takes(control, target, middle, center + distance));
    return isLarge ? [] : ["too small"];
}

/**
 * The controls in the element that a finger or a click cannot reach or hit, or only those that are too small for a
 * finger. Each part that scrolls is then back at its place.
 */
export function FingerFaults(selector: string, isForSize = false): string {
    const places = [...document.querySelectorAll(_scrollers)].map(part => [part, part.scrollTop] as const);
    const controls = [...Need(selector).querySelectorAll<HTMLElement>("button, input, textarea, select, summary")]
        .filter(IsShown);
    const faults = controls.flatMap(control => {
        const found = isForSize ? SizeFaults(control) : ReachFaults(control);
        return found.length === 0 ? [] : [`${NameOf(control).slice(0, 40)}: ${found.join(" and ")}`];
    });
    places.forEach(([part, top]) => {
        part.scrollTop = top;
    });
    return controls.length === 0 ? "no control" : FaultText(faults);
}