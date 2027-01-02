import { writeSync } from "node:fs";
import { HasCode } from "../real-app-tests/driver/HasCode.ts";
import type { ICheckResult } from "../test-report/ICheckResult.ts";
import { MostTries } from "../test-report/MostTries.ts";

/** The most failed checks that get another try. More of them have a cause that another try does not remove. */
const _mostRetried = 20;

/** The most letters of a failure that a try keeps. */
const _longestFailure = 6_000;

/** The code of the error for a pipe that is full. */
const _fullPipe = "EAGAIN";

/** What a try of a check gave: null when it passed, why it failed, or undefined without a result. */
type Outcome = string | null | undefined;

/**
 * Writes the text to the log at once. console.log can wait when the log is a pipe on Linux, and a retry stops this
 * process meanwhile. A full pipe takes only a part or none, so this goes on with the rest until all is written.
 */
function WriteLog(text: string): void {
    let rest = Buffer.from(text);

    while (rest.length > 0) {
        try {
            rest = rest.subarray(writeSync(process.stdout.fd, rest));
        } catch (error) {
            if (!HasCode(error, _fullPipe)) {
                throw error;
            }
        }
    }
}

/** The outcome as a try, in which a missing result is a failure. */
function TryOf(outcome: Outcome): string | null {
    const failure = outcome === undefined ? "The check has no result, so it did not run." : outcome;
    return failure?.slice(0, _longestFailure) ?? null;
}

/**
 * The tries of each check. The first ones are given by the names of the checks: null for one that passed, and else why
 * it failed. Each check that failed runs again until it passes or has no try left. Writes the failures before that,
 * because the job can reach its time limit during many slow retries. When more checks failed than may get another try,
 * none of them runs again and this writes nothing.
 */
export function RetryFailed(first: ReadonlyMap<string, string | null>, again: (name: string) => Outcome,
    write = WriteLog): readonly ICheckResult[] {
    const checks = [...first].map(([name, failure]) => ({ Name: name, Tries: [TryOf(failure)] }));
    const failed = checks.filter(({ Tries: [failure] }) => failure !== null);

    if (failed.length > _mostRetried) {
        return checks;
    }

    failed.forEach(({ Name: name, Tries: [failure] }) => {
        write(`Failed on the first try: ${name}\n${String(failure)}\n`);
    });
    failed.forEach(({ Name: name, Tries: tries }) => {
        while (tries.at(-1) !== null && tries.length < MostTries) {
            tries.push(TryOf(again(name)));
        }
    });
    return checks;
}