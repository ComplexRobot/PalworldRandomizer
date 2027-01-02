/** Whether the value is an object, so that its fields can be read. */
export function IsObject(value: unknown): value is Readonly<Record<string, unknown>> {
    return typeof value === "object" && value !== null;
}