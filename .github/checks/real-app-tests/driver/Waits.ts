import { LateError } from "./LateError.ts";
import { Limits } from "./Limits.ts";

/** The milliseconds between two looks at something that tells no change, such as a file. */
const _lookPause = 3;

/**
 * Looks again and again until the look gives a value, and gives that. Serves for what tells no change, such as a file
 * or a process. The text of the failure holds what describe gives.
 */
export async function LookFor<Result>(what: string,
    look: () => Result | null | undefined | false | Promise<Result | null | undefined | false>,
    describe: () => string = () => "", limit: number = Limits.Step): Promise<Result> {
    const end = performance.now() + limit;

    for (;;) {
        const found = await look();

        if (found !== null && found !== undefined && found !== false) {
            return found;
        }

        if (performance.now() > end) {
            throw new LateError(`${what}: not within ${String(limit)} ms. ${describe()}`);
        }

        await new Promise(resolve => {
            setTimeout(resolve, _lookPause);
        });
    }
}