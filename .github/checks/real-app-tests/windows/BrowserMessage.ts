/** What the message in the protocol of the browser holds at the end of the path of names, or undefined. */
export function PartOf(message: unknown, ...path: readonly string[]): unknown {
    return path.reduce<unknown>((part, name) =>
        typeof part === "object" && part !== null ? Reflect.get(part, name) : undefined, message);
}

/** The text at the end of the path. */
export function TextOf(message: unknown, ...path: readonly string[]): string {
    const part = PartOf(message, ...path);
    return typeof part === "string" ? part : "";
}