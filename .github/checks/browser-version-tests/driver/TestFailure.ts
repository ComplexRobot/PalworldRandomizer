/** A failure of a test whose message says everything, so that nobody needs its place in the code. */
export class TestFailure extends Error {
    /** Takes the message. */
    public constructor(message: string) {
        super(message);
        this.name = "TestFailure";
    }
}