// The driver puts the text of this file without its types into the served page, in an element whose data-link names the
// address of the driver. The page takes scripts from there and sends back what they give. That address has a port of
// its own, so the service worker of the app sees none of it. The file imports nothing but types.
import type { IJsonReader } from "../driver/IJsonReader.ts";
import type { IPageMessage } from "./IPageMessage.ts";
import type { IPageScript } from "./IPageScript.ts";

/** Runs a text as a script of the page. */
declare interface IScriptRunner {
    /** Runs the text and gives its value. */
    eval(text: string): Promise<string>;
}

/** Connects the page to the driver at the address. */
function ConnectPage(address: string): void {
    const reader: IJsonReader<IPageScript> = JSON;
    const runner: IScriptRunner = globalThis;
    const link = new EventSource(address);
    let isLeaving = false;

    /** Sends the message, also while the page goes away. */
    function Tell(message: IPageMessage): void {
        fetch(address, { method: "POST", body: JSON.stringify(message), keepalive: true }).catch(() => {
            // Without the driver, nobody needs the message, and a new error would send one more.
            link.close();
        });
    }

    /** Tells the driver of the error. A page that goes away breaks its downloads off, and nobody sees those errors. */
    function TellFault(fault: string): void {
        if (!isLeaving) {
            Tell({ Fault: fault });
        }
    }

    addEventListener("beforeunload", () => {
        isLeaving = true;
    });
    link.addEventListener("message", ({ data }: MessageEvent<string>) => {
        const { Id: id, Body: body } = reader.parse(data);
        runner.eval(`(async () => {${body}\n})()`).then(value => {
            Tell({ Id: id, Value: value });
        }, (error: unknown) => {
            Tell({ Id: id, Error: String(error) });
        });
    });
    addEventListener("error", event => {
        TellFault(event.message);
    });
    addEventListener("unhandledrejection", event => {
        TellFault(String(event.reason));
    });
    const { error: log } = console;

    /** Logs the error and tells the driver of it. */
    console.error = (...values: readonly unknown[]): void => {
        TellFault(values.map(String).join(" "));
        log(...values);
    };
}

ConnectPage(document.currentScript?.dataset.link ?? "");