/** Whether both values have the same JSON text. */
export function SameJson(first: unknown, second: unknown): boolean {
    return JSON.stringify(first) === JSON.stringify(second);
}