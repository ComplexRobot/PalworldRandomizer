/** What a switch for several things shows: that all of them are on, that all are off, or that they differ. */
export type SwitchState = "On" | "Off" | "Mixed";

/** What the switch shows when these states, true for on, occur among its things. Without any thing it shows Off. */
export function SwitchStateOf(states: ReadonlySet<boolean>): SwitchState {
    if (states.size > 1) {
        return "Mixed";
    }

    return states.has(true) ? "On" : "Off";
}