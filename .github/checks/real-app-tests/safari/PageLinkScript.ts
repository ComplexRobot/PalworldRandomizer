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

/**
 * How many characters of the start of a long error the page tells. That message is a kept one, and WebKit refuses a
 * kept one when those on their way then have more than 64 KiB together. In JSON, a character takes at most 6 bytes.
 */
const _faultStart = 4000;

/** How many characters of the end of a long error the page tells, because the end often names the cause. */
const _faultEnd = 1000;

/** The error, or the start and the end of a long one with its length. */
function Shorten(fault: string): string {
    return fault.length <= _faultStart + _faultEnd ? fault
        : `${fault.slice(0, _faultStart)}... The whole error has ${String(fault.length)} characters and ends with: ${
            fault.slice(-_faultEnd)}`;
}

/** Hands each error of the page and each one that it logs to the function. */
function FollowFaults(tell: (fault: string) => void): void {
    addEventListener("error", event => {
        tell(event.message);
    });
    addEventListener("unhandledrejection", event => {
        tell(String(event.reason));
    });
    const { error: log } = console;

    /** Logs the error and hands it on. */
    console.error = (...values: readonly unknown[]): void => {
        tell(values.map(String).join(" "));
        log(...values);
    };
}

/** Connects the page to the driver at the address. */
function ConnectPage(address: string): void {
    const reader: IJsonReader<IPageScript> = JSON;
    const runner: IScriptRunner = globalThis;
    const link = new EventSource(address);
    let isLeaving = false;

    /** Sends the message. A kept one arrives also when the page goes away at once, but WebKit limits its size. */
    function Send(message: IPageMessage, isKept = false): Promise<Response> {
        return fetch(address, { method: "POST", body: JSON.stringify(message), keepalive: isKept });
    }

    /** Ends the link. Without the driver, nobody needs a message, and a new error would send one more. */
    function End(): void {
        link.close();
    }

    /**
     * Tells the driver what the script of the number gave, or that this did not get through and how long it is. A page
     * that goes away can break its answer off, which is no error, so it only ends the link.
     */
    function TellValue(id: number, value: string): void {
        Send({ Id: id, Value: value }).catch(async (error: unknown) => {
            if (isLeaving) {
                End();
                return;
            }

            const answer = `its answer of ${String(value.length)} characters`;
            await Send({ Id: id, Error: `The page could not send ${answer}: ${String(error)}` });
        }).catch(End);
    }

    /** Tells the driver of the error. A page that goes away breaks its downloads off, and nobody sees those errors. */
    function TellFault(fault: string): void {
        if (!isLeaving) {
            const message = { Fault: Shorten(fault) };
            Send(message, true).catch(() => Send(message)).catch(End);
        }
    }

    addEventListener("beforeunload", () => {
        isLeaving = true;
    });
    link.addEventListener("message", ({ data }: MessageEvent<string>) => {
        const { Id: id, Body: body } = reader.parse(data);
        runner.eval(`(async () => {${body}\n})()`).then(value => {
            TellValue(id, value);
        }, (error: unknown) => {
            Send({ Id: id, Error: String(error) }).catch(End);
        });
    });
    FollowFaults(TellFault);
}

ConnectPage(document.currentScript?.dataset.link ?? "");