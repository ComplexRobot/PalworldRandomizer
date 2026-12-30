/** Whether the value is an object or a list, so that its parts can be read. */
export function IsObject(value: unknown): value is Readonly<Record<string, unknown>> {
    return typeof value === "object" && value !== null;
}