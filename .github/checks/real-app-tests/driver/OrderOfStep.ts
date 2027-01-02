import type { InputStep } from "./InputStep.ts";

/** The microseconds of a millisecond. */
const _microseconds = 1000;

/** The letter of the order that presses a button of the mouse. */
const _press = "d";

/** The order that presses the left button. */
export const LeftPress = `${_press}1`;

/** The text that orders the step from a probe, where the function gives the number of a key on the system. */
export function OrderOfStep(step: InputStep, numberOf: (key: string) => number): string {
    if ("Move" in step) {
        return `m${step.Move.join(",")}`;
    }

    if ("Down" in step) {
        return `${_press}${String(step.Down)}`;
    }

    if ("Up" in step) {
        return `u${String(step.Up)}`;
    }

    if ("Pause" in step) {
        return `p${String(Math.round(step.Pause * _microseconds))}`;
    }

    return "Press" in step ? `k${String(numberOf(step.Press))}` : `K${String(numberOf(step.Release))}`;
}