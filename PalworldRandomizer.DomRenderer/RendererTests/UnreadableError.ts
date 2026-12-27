/** An error with the message, as one of C#: a look at its stack throws the refusal. */
export function UnreadableError(message: string, refusal: Error): Error {
    return Object.defineProperty(new Error(message), "stack", {
        /** Refuses the stack. */
        get() {
            throw refusal;
        },
    });
}