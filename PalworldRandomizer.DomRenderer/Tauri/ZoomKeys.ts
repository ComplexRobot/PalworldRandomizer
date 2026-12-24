import type { KeyPress } from "../UI/Shortcuts/KeyPress.ts";

/** What a key does to the size of the page. */
type ZoomStep = "Larger" | "Smaller" | "Normal";

/** The scale of a page that no key changed. */
export const NormalScale = 1;

/** The scales that the keys choose from, from the smallest to the largest, which Chromium offers too. */
const _scales: readonly number[] = [0.5, 0.67, 0.75, 0.8, 0.9, NormalScale, 1.1, 1.25, 1.5, 1.75, 2];

/** What each key does with the modifier key of the system, by the character that it types. */
const _steps: ReadonlyMap<string, ZoomStep> = new Map([["+", "Larger"], ["=", "Larger"], ["-", "Smaller"],
    ["0", "Normal"]]);

/** The code of the key with the zero, which types a letter on a French keyboard. */
const _zeroCode = "Digit0";

/** What the key press does to the size of the page, if anything. */
function StepOf(press: KeyPress, isMac: boolean): ZoomStep | undefined {
    const [modifier, other] = isMac ? [press.metaKey, press.ctrlKey] : [press.ctrlKey, press.metaKey];

    if (!modifier || other || press.altKey) {
        return undefined;
    }

    return _steps.get(press.key) ?? (press.code === _zeroCode ? "Normal" : undefined);
}

/**
 * The scale of the page after the key press on a page of the scale, or undefined when the key does not change the size.
 * The largest page gets no larger and the smallest one no smaller.
 */
export function ScaleAfter(press: KeyPress, scale: number, isMac: boolean): number | undefined {
    switch (StepOf(press, isMac)) {
        case "Larger":
            return _scales.find(other => other > scale) ?? scale;
        case "Smaller":
            return _scales.findLast(other => other < scale) ?? scale;
        case "Normal":
            return NormalScale;
        case undefined:
            return undefined;
    }
}