import type { IHistory } from "../History/IHistory.ts";
import type { PageName } from "./PageName.ts";

/** A page that is open in a tab. */
export interface IPage {
    /** The name of the page. */
    readonly Name: PageName;

    /** The history of the page, which begins when the page opens. */
    readonly History: IHistory;
}