import type { TestApp } from "./TestApp.ts";

/** Presses the control that the look finds, in the way of one kind of user. */
export type Press = (target: () => HTMLElement | null) => Promise<void>;

/** A press by a script, for the way to the start of a test. */
export function ByScript(app: TestApp): Press {
    return target => app.Jump(target);
}

/** A press by the mouse. */
export function ByMouse(app: TestApp): Press {
    return target => app.Click(target);
}

/** A press by a finger. */
export function ByFinger(app: TestApp): Press {
    return target => app.Tap(target);
}