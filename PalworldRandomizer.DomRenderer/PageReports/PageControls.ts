import type { IControlState } from "./IControlState.ts";
import { IsShown } from "./PageContents.ts";

/** A control of the app that the tests use. */
type AppControl = HTMLButtonElement | HTMLInputElement | HTMLSelectElement;

/** The selector of these controls. */
const _controlSelector = "button, input, select";

/** The types of an input that is on or off. */
const _switchTypes: readonly string[] = ["checkbox", "radio"];

/** How far inside the edges of a control the page looks for what lies on top there, in CSS pixels. */
const _edgeDepth = 2;

/** The name of the control for a screen reader, which stands in aria-label or is the text of a button. */
function NameOf(control: AppControl): string {
    return control.getAttribute("aria-label") ?? (control.localName === "button" ? control.textContent : "");
}

/** The value of the control in words, which is empty for a button. */
function ValueOf(control: AppControl): string {
    if (control.localName === "select") {
        return control.querySelector("option:checked")?.textContent ?? "";
    }

    if (_switchTypes.includes(control.type)) {
        return control.matches(":checked") ? "On" : "Off";
    }

    return control.value;
}

/** Reads the controls of the app by their names. It changes nothing in the page. */
export class PageControls {
    /** The document of the page. */
    private readonly _document: Document;

    /** Reads the page of the document. */
    public constructor(document: Document) {
        this._document = document;
    }

    /** The present state of the control of the name. */
    public StateOf(name: string): IControlState {
        const shown = Array.from(this._document.querySelectorAll<AppControl>(_controlSelector))
            .filter(control => NameOf(control) === name && IsShown(control));
        const control = shown.length === 1 ? shown[0] : undefined;
        const place = control?.getBoundingClientRect();
        return {
            Count: shown.length,
            Value: control === undefined ? "" : ValueOf(control),
            Selected: this.SelectedText(),
            Disabled: control?.disabled ?? false,
            Focused: control !== undefined && control === this._document.activeElement,
            Reachable: control !== undefined && this.IsReachable(control),
            Left: place?.left ?? 0,
            Top: place?.top ?? 0,
            Width: place?.width ?? 0,
            Height: place?.height ?? 0,
            PageWidth: this._document.documentElement.clientWidth,
        };
    }

    /**
     * Whether the control is on top at its middle and near the middle of each edge. The corners of a round control are
     * no part of it.
     */
    private IsReachable(control: AppControl): boolean {
        const { left, top, width, height } = control.getBoundingClientRect();
        const middle = left + (width / 2);
        const center = top + (height / 2);
        const points = [
            [middle, center],
            [left + _edgeDepth, center],
            [left + width - _edgeDepth, center],
            [middle, top + _edgeDepth],
            [middle, top + height - _edgeDepth],
        ] as const;
        return points.every(([across, down]) => this._document.elementFromPoint(across, down) === control);
    }

    /** The text that is selected in the text box with the focus, or else in the page, which can leave that box out. */
    private SelectedText(): string {
        const textBox = Array.from(this._document.querySelectorAll("input"))
            .find(input => input === this._document.activeElement);
        const text = textBox?.value.slice(textBox.selectionStart ?? 0, textBox.selectionEnd ?? 0) ?? "";
        return text === "" ? this._document.getSelection()?.toString() ?? "" : text;
    }
}