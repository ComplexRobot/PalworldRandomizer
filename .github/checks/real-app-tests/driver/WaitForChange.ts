import { LateError } from "./LateError.ts";

/** What tells of its changes. */
interface IChanging {
    /** Calls the listener after each change until the returned call. */
    Follow(listener: () => void): () => void;
}

/**
 * Returns once the test passes, which runs now and after each change. Fails with the error that the test throws, and
 * after the milliseconds of the limit with the text of the function.
 */
export async function WaitForChange(source: IChanging, limit: number, test: () => boolean,
    describe: () => string): Promise<void> {
    const { promise, resolve, reject } = Promise.withResolvers<null>();

    /** Runs the test. */
    function Look(): void {
        try {
            if (test()) {
                resolve(null);
            }
        } catch (error: unknown) {
            reject(error);
        }
    }

    const stop = source.Follow(Look);
    const timer = setTimeout(() => {
        reject(new LateError(describe()));
    }, limit);
    Look();

    try {
        await promise;
    } finally {
        clearTimeout(timer);
        stop();
    }
}