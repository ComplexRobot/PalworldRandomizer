/** A one-line summary at column zero. */
export const TopLevel = 1;

/**
 * A summary at column zero that spans more than one line.
 * @param value - The value to return.
 * @returns The value.
 * @throws Error when the value is not a number.
 */
export function Identity(value: number): number {
    return value;
}

/** A class whose members carry documentation at four spaces. */
export class Holder {
    /** A one-line summary at four spaces. */
    public readonly Value = 1;

    /**
     * A summary at four spaces that spans more than one line.
     *
     * @param value - The value to return.
     * @returns The value.
     */
    public Same(value: number): number {
        return value;
    }
}