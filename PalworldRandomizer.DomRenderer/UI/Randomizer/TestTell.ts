import { act } from "@testing-library/react";
import type { GameDataState } from "../Host/GameDataState.js";

/** The function that has .NET tell a state and returns once the page shows it. */
export function TellInPage(tell: (state: GameDataState) => void): (state: GameDataState) => void {
    return state => {
        act(() => {
            tell(state);
        });
    };
}