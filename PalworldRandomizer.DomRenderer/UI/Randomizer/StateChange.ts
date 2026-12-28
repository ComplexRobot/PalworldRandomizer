import type { IRandomizerState } from "./IRandomizerState.ts";

/** A change of the user, which the settings on the page and the saved ones take alike. */
export type StateChange = (state: IRandomizerState) => IRandomizerState;