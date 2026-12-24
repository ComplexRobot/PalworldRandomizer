/**
 * The text of an error, followed by its stack where it has one. The stack of V8 starts with the text, and those of
 * WebKit and Gecko leave it out.
 */
export function ErrorText(error: unknown): string {
    const text = String(error);
    const stack = error instanceof Error ? error.stack ?? "" : "";
    return stack.startsWith(text) ? stack : `${text}\n${stack}`.trimEnd();
}