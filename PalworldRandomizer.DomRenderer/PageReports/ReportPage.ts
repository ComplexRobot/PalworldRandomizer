import { ErrorLogKey } from "../Renderer/ErrorLogKey.ts";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { IsSecurityError } from "../Renderer/IsSecurityError.ts";
import { ContentsOrders } from "./ContentsOrders.ts";
import { PageContents } from "./PageContents.ts";
import { PageReporter } from "./PageReporter.ts";
import { PageState } from "./PageState.ts";

/** The address of the test server that takes the messages, in the folder above that of this script. */
const _messagesAddress = "../reports";

/** The method of a request that carries a message, which the test server takes for nothing else. */
const _messageMethod = "report";

/** The address at which the test server gives its order, in the same folder. */
const _orderAddress = "../order";

/** The name of the global function that gives the .NET runtime of a number, once that runtime has loaded. */
const _runtimeFinder = "getDotnetRuntime";

/** The number of the app's .NET runtime. */
const _runtimeNumber = 0;

/** The name of the function with which a page saves a value in a database. */
const _saveName = "put";

/** The milliseconds between two looks at .NET, the error log and the order of the test server. */
const _lookMilliseconds = 200;

/** Sends the message to the test server, also from a page that closes. The tests see a gap for a lost message. */
function Send(message: string): void {
    fetch(new URL(_messagesAddress, import.meta.url).href, { method: _messageMethod, body: message, keepalive: true })
        .catch((error: unknown) => {
            console.warn(`The page could not send a report to the test server: ${String(error)}`);
        });
}

/** The text of the order that the test server gives, empty when it gives none or does not answer. */
async function ReadOrder(): Promise<string> {
    try {
        const response = await fetch(new URL(_orderAddress, import.meta.url).href, { cache: "no-store" });
        return await response.text();
    } catch (error: unknown) {
        console.warn(`The page could not read the order of the test server: ${String(error)}`);
        return "";
    }
}

/** Carries out the order that the test server gives. */
async function FollowOrder(orders: ContentsOrders): Promise<void> {
    orders.CarryOut(await ReadOrder());
}

/** The app's error log, empty when the app logged nothing or the browser blocks the storage. */
function ReadErrorLog(): string {
    try {
        return localStorage.getItem(ErrorLogKey) ?? "";
    } catch (error: unknown) {
        if (IsSecurityError(error)) {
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

/** Calls the function with the name of each game file once the browser has saved its handle in the database. */
function WatchKeptFiles(tell: (name: string) => void): void {
    const save: unknown = Reflect.get(IDBObjectStore.prototype, _saveName);

    if (typeof save !== "function") {
        throw new Error("The browser has no database.");
    }

    Reflect.set(IDBObjectStore.prototype, _saveName, new Proxy(save, {
        /** Saves the value under the key, and watches for the end of the change of a handle. */
        apply(target, store: unknown, values: unknown[]): unknown {
            const [value, key] = values;

            if (store instanceof IDBObjectStore && value instanceof FileSystemFileHandle && typeof key === "string") {
                store.transaction.addEventListener("complete", () => {
                    tell(key);
                });
            }

            return Reflect.apply(target, store, values);
        },
    }));
}

/** Reports the state of the page as the answer to the order, or why the page cannot read it. */
async function TellState(state: PageState, reporter: PageReporter, order: number): Promise<void> {
    try {
        reporter.ReportState(order, await state.Read());
    } catch (error: unknown) {
        reporter.ReportState(order, `The page could not read its state: ${ErrorText(error)}`);
    }
}

/** Reports what this page sees to the test server, and carries out its orders. One that fails counts as an error. */
function Start(): void {
    const reporter = new PageReporter(document, ReadErrorLog, Send);
    WatchKeptFiles(name => {
        reporter.ReportKeptFile(name);
    });
    const pageState = new PageState(document);
    const orders = new ContentsOrders(new PageContents(document), (order, state) => {
        reporter.ReportContents(order, state);
    }, order => {
        TellState(pageState, reporter, order).catch(reportError);
    });
    setInterval(() => {
        reporter.ReportDotNet(IsDotNetLoaded());
        reporter.ReportLoggedErrors();
        FollowOrder(orders).catch(reportError);
    }, _lookMilliseconds);
}

Start();