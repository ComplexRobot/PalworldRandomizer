/**
 * The milliseconds after the start of its program at which a runner stops waiting for its tests. The step of each
 * runner has a limit of five minutes, after which GitHub ends it without a report.
 */
const _deadline = 240_000;

/** What a try shows that still ran at the deadline. */
export const UnfinishedTry = "The time of the part was over before this try ended.";

/** The milliseconds until the deadline, 0 after it. */
export function TimeLeft(): number {
    return Math.max(0, _deadline - performance.now());
}

/**
 * Settles as the work does, or with null at the deadline, so that the part can still report what it has. Start no try
 * after that, and give each try that still runs the text of UnfinishedTry. A check without a try fails by itself. A
 * runner that waits until its program has nothing left to do passes false, so that this wait does not count.
 */
export async function BeforeDeadline<Value>(work: Promise<Value>, keepsProgram = true): Promise<Value | null> {
    const { promise: end, resolve } = Promise.withResolvers<null>();
    const timer = setTimeout(resolve, TimeLeft(), null);

    if (!keepsProgram) {
        timer.unref();
    }

    try {
        return await Promise.race([work, end]);
    } finally {
        clearTimeout(timer);
    }
}