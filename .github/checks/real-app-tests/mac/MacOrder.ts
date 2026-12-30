import type { InputStep } from "../driver/InputStep.ts";

/** The codes that macOS gives the keys of a keyboard of the United States. */
const _keyCodes: Readonly<Record<string, number>> = {
    Command: 55, Shift: 56, Alt: 58, Control: 59, Enter: 36, Escape: 53, Tab: 48, Backspace: 51,
    Down: 125, Up: 126, " ": 49,
    a: 0, s: 1, d: 2, f: 3, h: 4, g: 5, z: 6, x: 7, c: 8, v: 9, b: 11, q: 12, w: 13,
    e: 14, r: 15, y: 16, t: 17, o: 31, u: 32, i: 34, p: 35, l: 37, j: 38, k: 40, n: 45,
    m: 46,
    1: 18, 2: 19, 3: 20, 4: 21, 6: 22, 5: 23, 9: 25, 7: 26, 8: 28, 0: 29,
    "=": 24, "-": 27, "]": 30, "[": 33, "'": 39, ";": 41, "\\": 42, ",": 43, "/": 44, ".": 47, "`": 50,
};

/** The microseconds in a millisecond. */
const _microseconds = 1000;

/** The code of the key. */
function CodeOf(key: string): string {
    const code = _keyCodes[key];

    if (code === undefined) {
        throw new Error(`No key of macOS has the name ${key}.`);
    }

    return String(code);
}

/** The step of input as MacInput.h names it. */
export function MacOrderOf(step: InputStep): string {
    if ("Move" in step) {
        return `m${step.Move.join(",")}`;
    }

    if ("Down" in step) {
        return `d${String(step.Down)}`;
    }

    if ("Up" in step) {
        return `u${String(step.Up)}`;
    }

    if ("Pause" in step) {
        return `p${String(Math.round(step.Pause * _microseconds))}`;
    }

    return "Press" in step ? `k${CodeOf(step.Press)}` : `K${CodeOf(step.Release)}`;
}