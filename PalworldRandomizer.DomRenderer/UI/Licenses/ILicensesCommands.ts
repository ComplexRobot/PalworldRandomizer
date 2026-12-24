import type { FollowedState } from "../Shared/FollowedState.ts";
import type { INoticesState } from "./INoticesState.ts";

/** The licenses of everything of others that the app ships, as components follow them, and how to load them. */
export interface ILicensesCommands {
    /** What the app has of the licenses, which only the command changes. */
    readonly State: FollowedState<INoticesState>;

    /** Loads the licenses, also after a load that failed. Does nothing when they are loaded or a load runs. */
    Load(): void;
}