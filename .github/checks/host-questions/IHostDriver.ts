import type { IStartOutcome } from "./IStartOutcome.ts";
import type { Situation } from "./Situation.ts";

/** Starts the app of one system for the questions. */
export interface IHostDriver {
    /** Starts the app in the situation, and settles once it has ended. */
    Ask(situation: Situation): Promise<IStartOutcome>;

    /** Ends what serves all starts. A further call does what one that failed left over. */
    End(): void;
}