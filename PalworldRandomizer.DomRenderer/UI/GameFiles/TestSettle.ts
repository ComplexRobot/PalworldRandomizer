import { setImmediate as NextTurn } from "node:timers/promises";
import { act } from "@testing-library/react";

/** Waits until the page shows what the answers of the host so far change. */
export function Settle(): Promise<void> {
    return act(() => NextTurn());
}