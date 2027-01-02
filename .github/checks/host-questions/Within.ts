import { LateError } from "../real-app-tests/driver/LateError.ts";

/** The milliseconds that the work has unless the caller says otherwise. */
const _usualLimit = 10_000;

/** Settles as the work does, or fails with its name once the milliseconds are over, because a page or app can hang. */
export async function Within<Value>(name: string, work: Promise<Value>, limit = _usualLimit): Promise<Value> {
    const { promise: over, reject } = Promise.withResolvers<never>();
    const timer = setTimeout(() => {
        reject(new LateError(`${name}: not within ${String(limit)} ms`));
    }, limit);

    try {
        return await Promise.race([work, over]);
    } finally {
        clearTimeout(timer);
    }
}