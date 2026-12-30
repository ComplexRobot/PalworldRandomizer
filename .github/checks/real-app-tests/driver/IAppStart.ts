import type { UserData } from "./UserData.ts";

/** What the app gets at a start. */
export interface IAppStart {
    /** The folders of the user. */
    readonly User: UserData;

    /** More variables of its environment. */
    readonly Variables: Readonly<Record<string, string>>;

    /** Whether the start asks for a window that does not show, as a shortcut of Windows can. */
    readonly IsHidden: boolean;
}