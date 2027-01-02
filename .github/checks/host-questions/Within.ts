import { setTimeout as Pause } from "node:timers/promises";

/** The milliseconds that a call to a browser or a page has unless it says otherwise. */
const _usualLimit = 10_000;

/** Settles as the work does, or fails with its name once the milliseconds are over, because a page can hang. */
export async function Within<Value>(name: string, work: Promise<Value>, limit = _usualLimit): Promise<Value> {
    const end = new AbortController();
    const late = Pause(limit, null, { signal: end.signal }).then(() => {
        throw new Error(`The browser did not end this within ${String(limit)} ms: ${name}.`);
    });

    try {
        return await Promise.race([work, late]);
    } finally {
        end.abort();
    }
}