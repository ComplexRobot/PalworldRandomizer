import type { ILateError } from "./ILateError.ts";
import type { ITestResult } from "./ITestResult.ts";
import { HasFailure, IsTestResult } from "./ResultForms.ts";

/** A test starts. */
interface ITestStarted {
    /** What the message tells. */
    readonly Kind: "TestStarted";

    /** The name of the test. */
    readonly Name: string;
}

/** A test ended. */
interface ITestEnded {
    /** What the message tells. */
    readonly Kind: "TestEnded";

    /** What became of the test. */
    readonly Result: ITestResult;
}

/** A test file ended with all its tests. */
interface IFileEnded {
    /** What the message tells. */
    readonly Kind: "FileEnded";

    /** Why the file failed beside its tests, or null when it did not. */
    readonly Failure: string | null;
}

/** The test runner of Node.js says which test started the work with an error. It does so before the process ends. */
interface IDiagnostic {
    /** What the message tells. */
    readonly Kind: "Diagnostic";

    /** The name of the test, with the short text of the error in quotes. */
    readonly Text: string;
}

/** What the process that runs the tests tells the one that started it. */
export type TestMessage = ITestStarted | ITestEnded | IFileEnded | ILateError | IDiagnostic;

/** The form of each kind of message: whether the message has the members that it needs beside its kind. */
const _forms: Readonly<Record<TestMessage["Kind"], (message: object) => boolean>> = {
    TestStarted: message => "Name" in message && typeof message.Name === "string",
    TestEnded: message => "Result" in message && IsTestResult(message.Result),
    FileEnded: HasFailure,
    LateError: message => HasFailure(message) && message.Failure !== null && "File" in message
        && typeof message.File === "string" && "Error" in message && typeof message.Error === "string",
    Diagnostic: message => "Text" in message && typeof message.Text === "string",
};

/** Whether the value is a message of the process that runs the tests. */
export function IsTestMessage(value: unknown): value is TestMessage {
    return typeof value === "object" && value !== null && "Kind" in value
        && Object.entries(_forms).some(([kind, hasForm]) => kind === value.Kind && hasForm(value));
}