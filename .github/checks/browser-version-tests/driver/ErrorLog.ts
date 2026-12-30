import { ErrorLogKey } from "../../../../PalworldRandomizer.DomRenderer/Renderer/ErrorLogKey.ts";
import { ErrorEntries } from "../../host-questions/ErrorEntries.ts";
import { SortedJson } from "./SortedJson.ts";
import type { Visit } from "./Visit.ts";

/** Whether the entry holds the text or fits the pattern. */
function IsAbout(entry: string, topic: string | RegExp): boolean {
    return typeof topic === "string" ? entry.includes(topic) : topic.test(entry);
}

/** The error log of the app in the storage of its page. */
export class ErrorLog {
    /** The page. */
    private readonly _visit: Visit;

    /** What the entries are about for which the test asked. */
    private readonly _asked: (string | RegExp)[] = [];

    /** Takes the page. */
    public constructor(visit: Visit) {
        this._visit = visit;
    }

    /** Waits until the log has exactly as many entries about the topic. */
    public async Has(step: string, topic: string | RegExp, count: number): Promise<void> {
        if (count > 0) {
            this._asked.push(topic);
        }

        await this._visit.Until(`${step}: entries of the error log about ${String(topic)}`, count, async () =>
            SortedJson((await this.About(topic)).length));
    }

    /** Waits until the log has as many entries about the topic or more, where the app may write one again. */
    public async HasAtLeast(step: string, topic: string | RegExp, count: number): Promise<void> {
        this._asked.push(topic);
        const entries = `${String(count)} entries of the error log or more about ${String(topic)}`;
        await this._visit.Until(`${step}: ${entries}`, true, async () =>
            SortedJson((await this.About(topic)).length >= count));
    }

    /** The entries for which the test did not ask, but for those that the pattern allows. */
    public async Others(allowed?: RegExp): Promise<readonly string[]> {
        return (await this.Entries()).filter(entry => !this._asked.some(topic => IsAbout(entry, topic))
            && allowed?.test(entry) !== true);
    }

    /** The text of the log, which is empty in a browser that blocks the storage, because the app keeps none there. */
    public async Text(): Promise<string> {
        return this._visit.Page.evaluate(key => {
            try {
                return localStorage.getItem(key) ?? "";
            } catch (error: unknown) {
                if (error instanceof DOMException && error.name === "SecurityError") {
                    return "";
                }

                throw error;
            }
        }, ErrorLogKey);
    }

    /** The entries about the topic. */
    private async About(topic: string | RegExp): Promise<readonly string[]> {
        return (await this.Entries()).filter(entry => IsAbout(entry, topic));
    }

    /** Every entry. */
    private async Entries(): Promise<readonly string[]> {
        return ErrorEntries(await this.Text());
    }
}