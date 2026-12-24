import { PageReporter } from "./PageReporter.ts";

/** The address of the test server that takes the messages, in the folder above that of this script. */
const _messagesAddress = "../reports";

/** The method of a request that carries a message, which the test server takes for nothing else. */
const _messageMethod = "report";

/** The key of local storage under which the browser app keeps its error log. */
const _errorLogKey = "Palworld-Randomizer/error-log.txt";

/** The name of the global function that gives the .NET runtime of a number, once that runtime has loaded. */
const _runtimeFinder = "getDotnetRuntime";

/** The number of the app's .NET runtime. */
const _runtimeNumber = 0;

/** The milliseconds between two looks at .NET and the error log. */
const _lookMilliseconds = 200;

/** Sends the message to the test server, also from a page that closes. The tests see a gap for a lost message. */
function Send(message: string): void {
    fetch(new URL(_messagesAddress, import.meta.url).href, { method: _messageMethod, body: message, keepalive: true })
        .catch((error: unknown) => {
            console.warn(`The page could not send a report to the test server: ${String(error)}`);
        });
}

/** The app's error log, empty when the app logged nothing or the browser blocks the storage. */
function ReadErrorLog(): string {
    try {
        return localStorage.getItem(_errorLogKey) ?? "";
    } catch (error: unknown) {
        if (error instanceof DOMException && error.name === "SecurityError") {
            return "";
        }

        throw error;
    }
}

/** Whether the app's .NET runtime has loaded. */
function IsDotNetLoaded(): boolean {
    const finder: unknown = Reflect.get(globalThis, _runtimeFinder);
    return typeof finder === "function" && Reflect.apply(finder, globalThis, [_runtimeNumber]) !== undefined;
}

/** Reports what this page sees to the test server. */
function Start(): void {
    const reporter = new PageReporter(document, ReadErrorLog, Send);
    setInterval(() => {
        reporter.ReportDotNet(IsDotNetLoaded());
        reporter.ReportLoggedErrors();
    }, _lookMilliseconds);
}

Start();