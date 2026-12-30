import type { TestEvent } from "node:test/reporters";
import { DescribeError } from "./DescribeError.ts";
import type { TestMessage } from "./TestMessage.ts";

/** How Node.js starts the diagnostic of an error that came after its test. */
const _lateErrorStart = "Error: ";

/** Why the test failed. The test runner of Node.js puts its own error around that of the test. */
function FailureOf(error: Error): string {
    return DescribeError(error.cause ?? error);
}

/** Whether the test failed only because a test in it did, which tells its failure itself. */
function HasFailedInside(error: Error): boolean {
    return "failureType" in error && error.failureType === "subtestsFailed";
}

/** What the event tells of a test, whose file is the test around all others, or of an error that came later. */
function MessageOf({ type, data }: TestEvent): TestMessage | null {
    if (type === "test:diagnostic" && data.message.startsWith(_lateErrorStart)) {
        return { Kind: "Diagnostic", Text: data.message };
    }

    if (type !== "test:pass" && type !== "test:fail") {
        return null;
    }

    const error = type === "test:fail" && !HasFailedInside(data.details.error) ? data.details.error : null;
    const failure = error === null ? null : FailureOf(error);
    return data.nesting === 0
        ? { Kind: "FileEnded", Failure: failure }
        : { Kind: "TestEnded", Result: { Name: data.name, Failure: failure } };
}

/** Sends the process that started this one what became of each test. The test runner of Node.js wants a text for it. */
export default async function* TestReporter(events: AsyncIterable<TestEvent>): AsyncGenerator<string> {
    for await (const event of events) {
        const message = MessageOf(event);

        if (message !== null) {
            process.send?.(message);
        }

        yield "";
    }
}