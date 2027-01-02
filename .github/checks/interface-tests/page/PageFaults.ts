import { FaultText } from "./FaultText.ts";
import { Controls, NameOf, Need, Shown, TextOf } from "./Looks.ts";

/** The controls that a finger hits on their own. The others lie in the area of a larger one. */
const _targets = "button:not(.description-button, .window-button, .close-tab), select, summary";

/** The largest side of a picture of the app in pixels. */
const _pictureLimit = 96;

/** What stands for the control in a fault. */
function Describe(control: Element): string {
    return `${control.className || control.tagName} "${NameOf(control).slice(0, 40)}"`;
}

/** What shows wrong at the control: too small for a finger, outside of the window, or a text that is cut off. */
function ControlDetails(control: HTMLElement, least: number): readonly string[] {
    const { left, right, width, height } = control.getBoundingClientRect();

    if (width === 0) {
        return [];
    }

    const isCut = control.matches("button:not([role=tab])") && control.scrollWidth > control.clientWidth + 2
        && getComputedStyle(control).overflow !== "visible";
    const faults = {
        "too small": control.matches(_targets) && Math.min(width, height) < least - 0.5,
        "outside of the window": right > innerWidth + 1 || left < -1,
        "text cut off": isCut,
    };
    return Object.entries(faults).filter(([, isFault]) => isFault)
        .map(([fault]) => `${fault}: ${Describe(control)} of ${String(Math.round(width))} x ${String(height)}`);
}

/** The open lists and messages that leave the window. */
function PopUpFaults(): readonly string[] {
    return Shown(".pop-up, .warning-message").filter(list => {
        const { left, top, right, bottom } = list.getBoundingClientRect();
        return left < -1 || top < -1 || right > innerWidth + 1 || bottom > innerHeight + 1;
    }).map(list => `leaves the window: ${list.className}`);
}

/** The controls without a name, which a screen reader cannot tell. */
export function NamelessControls(): string {
    return FaultText(Shown(Controls)
        .filter(control => control.getBoundingClientRect().width > 0 && NameOf(control) === "").map(Describe));
}

/** What shows wrong on any page: a control that is too small, a part or a text that does not fit, a large picture. */
export function PageDetails(): string {
    const frame = Need(".window");
    const least = Number.parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--least-target-size"));
    const wide = frame.scrollWidth - frame.clientWidth;
    const pictures = Shown("img").filter(picture => {
        const { width, height } = picture.getBoundingClientRect();
        return Math.max(width, height) > _pictureLimit;
    });
    return FaultText([
        ...wide > 0 ? [`the window is ${String(wide)} pixels too wide`] : [],
        ...Shown(Controls).flatMap(control => ControlDetails(control, least)),
        ...PopUpFaults(),
        ...pictures.map(picture => `large picture: ${picture.className}`),
    ]);
}

/** Whether the element holds the text, apart from line breaks. */
export function HasText(root: Element, text: string): boolean {
    return TextOf(root).includes(text.replaceAll(/\s+/g, " ").trim());
}