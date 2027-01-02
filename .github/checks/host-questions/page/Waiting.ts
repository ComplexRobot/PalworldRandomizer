/** The milliseconds between two looks. */
const _lookPause = 5;

/** The milliseconds of a wait that names no others, less than twice the time of every question that waits. */
const _usualWait = 4000;

/** Settles after the milliseconds. */
export function Pause(milliseconds: number): Promise<void> {
    return new Promise(resolve => {
        setTimeout(resolve, milliseconds);
    });
}

/** Looks until the check holds or the milliseconds are over. Gives whether it held. */
export async function Comes(check: () => boolean | Promise<boolean>, wait: number): Promise<boolean> {
    const end = performance.now() + wait;

    while (!await check()) {
        if (performance.now() >= end) {
            return false;
        }

        await Pause(_lookPause);
    }

    return true;
}

/** Settles once the check holds. Fails with what the question waited for when the milliseconds are over. */
export async function Until(name: string, check: () => boolean | Promise<boolean>, wait = _usualWait): Promise<void> {
    if (!await Comes(check, wait)) {
        throw new Error(`This did not come within ${String(wait)} ms: ${name}.`);
    }
}

/** What the call gives, or the text fails when it fails, which the host may do there. */
export async function AnswerOf(call: () => unknown): Promise<unknown> {
    try {
        return await call();
    } catch {
        return "fails";
    }
}