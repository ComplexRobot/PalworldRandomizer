import type { Mock } from "node:test";

/** The first argument of each call of the mock function, from the oldest call to the newest. */
export function FirstArguments<Argument>(called: Mock<(argument: Argument) => unknown>): readonly Argument[] {
    return called.mock.calls.map(call => call.arguments[0]);
}