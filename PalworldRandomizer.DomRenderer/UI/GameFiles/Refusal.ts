import type { GameDataState } from "../Host/GameDataState.js";

/** The state of a test that at least one file did not pass. */
export type Refusal = Extract<GameDataState, { readonly Kind: "Refused" }>;