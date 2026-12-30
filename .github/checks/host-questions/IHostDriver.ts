import type { MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";
import type { HostReport } from "./HostReport.ts";
import type { Situation } from "./Situation.ts";

/** Starts the app of one system for the questions. */
export interface IHostDriver {
    /** Where the host runs. */
    readonly System: MadeUpSystem;

    /** Starts the app in the situation, and settles with what its host and the made-up one answered. */
    Ask(situation: Situation): Promise<HostReport>;

    /** Ends what serves all starts. */
    End(): Promise<void>;
}