/** The error of a message that fails a check, which names the place of the failing value in the message. */
export class InvalidMessageError extends Error {
    /** The name of the error. */
    public override readonly name = "InvalidMessageError";
}