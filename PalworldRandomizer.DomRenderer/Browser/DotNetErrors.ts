import { ErrorMessage } from "../Renderer/ErrorMessage.ts";
import { ErrorText } from "../Renderer/ErrorText.ts";
import type { DotNetStartFailure } from "../UI/Host/DotNetStartFailure.js";
import type { BrowserErrorLog } from "./BrowserErrorLog.ts";

/** The parts of the window of a page that meet its errors. */
type ErrorPage = Pick<Window, "addEventListener" | "removeEventListener">;

/** The folder of .NET in the addresses of its scripts, which the stack of an error of .NET names. */
const _dotNetFolder = "/_framework/";

/** The messages about a file that did not load: those of .NET, and those of the browsers about a script. */
const _loadMessage = /^download '|^Failed to load resource|(?:imported module|importing a module)/i;

/** The messages about memory that the browser refused: those of the browsers, and the one that .NET makes of some. */
const _memoryMessage = /out of memory|too much memory|allocate memory/i;

/** Why .NET did not start, by the error that ended its start. */
export function StartFailureOf(error: unknown): DotNetStartFailure {
    const message = ErrorMessage(error);

    if (_loadMessage.test(message)) {
        return "NotLoaded";
    }

    return _memoryMessage.test(message) ? "NoMemory" : "NotStarted";
}

/**
 * Logs each error of the scripts of .NET that no code handles, and keeps it from the other listeners of the page, which
 * would show it to the user. .NET leaves such errors behind when it does not start, beside the one that ends its start.
 * Returns a function that ends this.
 */
export function TakeDotNetErrors(page: ErrorPage, log: BrowserErrorLog): () => void {
    /** Takes the event when the place of its error, a file or a stack, lies in the folder of .NET. */
    function Take(event: Event, place: string, text: string): void {
        if (place.includes(_dotNetFolder)) {
            event.stopImmediatePropagation();
            log.Add(text);
        }
    }

    /** Takes an error of .NET that no code caught. */
    function TakeError(event: ErrorEvent): void {
        const text = ErrorText(event.error ?? event.message);
        Take(event, `${event.filename}\n${text}`, text);
    }

    /** Takes a rejection of .NET that no code handled. */
    function TakeRejection(event: PromiseRejectionEvent): void {
        const text = ErrorText(event.reason);
        Take(event, text, text);
    }

    page.addEventListener("error", TakeError, { capture: true });
    page.addEventListener("unhandledrejection", TakeRejection, { capture: true });
    return () => {
        page.removeEventListener("error", TakeError, { capture: true });
        page.removeEventListener("unhandledrejection", TakeRejection, { capture: true });
    };
}