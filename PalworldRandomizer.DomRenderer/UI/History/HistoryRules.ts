import type { IHistory } from "./IHistory.ts";
import type { IHistoryEntry } from "./IHistoryEntry.ts";

/** The history of a page that opens: the one entry, which by default goes by the title of the page. */
export function NewHistory(entry: IHistoryEntry = { Text: null }): IHistory {
    return { Behind: [], Current: entry, Ahead: [] };
}

/** Whether an entry lies before the current one. */
export function CanGoBack(history: IHistory): boolean {
    return history.Behind.length > 0;
}

/** Whether an entry lies after the current one. */
export function CanGoForward(history: IHistory): boolean {
    return history.Ahead.length > 0;
}

/** Whether the history holds an entry beside the current one. */
export function HasOtherEntry(history: IHistory): boolean {
    return CanGoBack(history) || CanGoForward(history);
}

/** Puts the new entry after the current one and makes it current. The entries that were ahead leave the history. */
export function Visit(history: IHistory, entry: IHistoryEntry): IHistory {
    return { Behind: [history.Current, ...history.Behind], Current: entry, Ahead: [] };
}

/** Makes the entry current, or changes nothing when the history does not hold it. */
export function GoTo(history: IHistory, entry: IHistoryEntry | undefined): IHistory {
    const entries = [...history.Behind.toReversed(), history.Current, ...history.Ahead];
    const place = entries.findIndex(candidate => candidate === entry);
    return entry === undefined || place < 0 ? history
        : { Behind: entries.slice(0, place).reverse(), Current: entry, Ahead: entries.slice(place + 1) };
}

/** Makes the entry before the current one current, or changes nothing at the first one. */
export function GoBack(history: IHistory): IHistory {
    return GoTo(history, history.Behind[0]);
}

/** Makes the entry after the current one current, or changes nothing at the last one. */
export function GoForward(history: IHistory): IHistory {
    return GoTo(history, history.Ahead[0]);
}