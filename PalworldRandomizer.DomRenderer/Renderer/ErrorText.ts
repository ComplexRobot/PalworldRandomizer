/**
 * The stack of the error, which is empty when it has none. An error of C# asks .NET for its stack, which a .NET with
 * threads refuses on the page. The error of a stack that cannot be read then stands in place of the stack.
 */
function StackOf(error: Error): string {
    try {
        return error.stack ?? "";
    } catch (refusal: unknown) {
        return `Its stack cannot be read: ${ErrorText(refusal)}`;
    }
}

/**
 * The text of an error, followed by its stack where it has one. The stack of V8 starts with the text, and those of
 * WebKit and Gecko leave it out.
 */
export function ErrorText(error: unknown): string {
    const text = String(error);
    const stack = error instanceof Error ? StackOf(error) : "";
    return stack.startsWith(text) ? stack : `${text}\n${stack}`.trimEnd();
}