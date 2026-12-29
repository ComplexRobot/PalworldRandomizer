/** Does the step as many times as the rounds say, one after the other, and returns the milliseconds of each time. */
export function TimesOf(rounds: number, step: () => unknown): readonly number[] {
    return Array.from(Array(rounds).keys(), () => {
        const start = performance.now();
        step();
        return performance.now() - start;
    });
}