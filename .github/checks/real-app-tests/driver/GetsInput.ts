import type { ICheck } from "./ICheck.ts";

/** The kinds of checks whose apps get no input. */
const _kindsWithoutInput: readonly ICheck["Kind"][] = ["Apart", "Alone"];

/** Whether the apps of the check get input. */
export function GetsInput(check: ICheck): boolean {
    return !_kindsWithoutInput.includes(check.Kind);
}