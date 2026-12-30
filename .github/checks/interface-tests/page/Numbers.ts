/** The whole numbers from zero on, as many as the count says. */
export function Numbers(count: number): readonly number[] {
    return [...new Array<undefined>(count).keys()];
}