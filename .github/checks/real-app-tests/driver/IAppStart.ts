import type { UserData } from "./UserData.ts";

/** What the app gets at a start. */
export interface IAppStart {
    /** The folders of the user. */
    readonly User: UserData;

    /** More variables of its environment. */
    readonly Variables: Readonly<Record<string, string>>;
}