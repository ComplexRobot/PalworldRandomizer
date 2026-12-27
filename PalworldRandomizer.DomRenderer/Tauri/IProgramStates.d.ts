import type { ProgramState } from "./ProgramState.js";

/** The states of the app's program. */
export interface IProgramStates {
    /** Hands the callback each state of the program from now on. */
    Watch(changed: (state: ProgramState) => void): void;
}