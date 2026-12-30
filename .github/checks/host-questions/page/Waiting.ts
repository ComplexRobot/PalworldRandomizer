/** The milliseconds between two looks. */
const _lookPause = 5;

/** The most looks, after which the host that asks has long counted the answer as late. */
const _mostLooks = 20_000;

/** Settles after the milliseconds. */
export function Pause(milliseconds: number): Promise<void> {
    return new Promise(resolve => {
        setTimeout(resolve, milliseconds);
    });
}

/** Settles once the check holds. */
export async function Until(check: () => boolean | Promise<boolean>): Promise<void> {
    for (let looks = 0; looks < _mostLooks && !await check(); looks++) {
        await Pause(_lookPause);
    }
}

/** What the call gives, or the text fails when it fails. */
export async function AnswerOf(call: () => unknown): Promise<unknown> {
    try {
        return await call();
    } catch {
        return "fails";
    }
}