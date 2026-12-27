import { ErrorMessage } from "../Renderer/ErrorMessage.ts";
import { ErrorOfEvent } from "../Renderer/ErrorOfEvent.ts";
import { ErrorText } from "../Renderer/ErrorText.ts";
import type { DotNetStartFailure } from "../UI/Host/DotNetStartFailure.js";

/** The parts of the window of a page that meet its errors. */
type ErrorPage = Pick<Window, "addEventListener" | "removeEventListener">;

/** The folder of .NET in the addresses of its scripts, which the stack of an error of .NET names. */
const _dotNetFolder = "/_framework/";

/**
 * The messages about a file that did not load: those of .NET, those of the browsers about a script, and that of Firefox
 * about a connection that broke in the middle of a file.
 */
const _loadMessage = /^download '|^Failed to load resource|import(?:ed|ing a) module|^The operation was aborted/i;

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
 * Hands take each error of the scripts of .NET that no code handles, and keeps it from the listeners that the page adds
 * after this call, such as those of the UI, which would show it to the user. .NET leaves such errors behind when it
 * does not start. Returns a function that ends this.
 */
export function TakeDotNetErrors(page: ErrorPage, take: (error: unknown) => void): () => void {
    /** Takes the event when the place of its error, a file or a stack, lies in the folder of .NET. */
    function Take(event: Event, place: string, error: unknown): void {
        if (place.includes(_dotNetFolder)) {
            event.stopImmediatePropagation();
            take(error);
        }
    }

    /** Takes an error of .NET that no code caught. */
    function TakeError(event: ErrorEvent): void {
        const error = ErrorOfEvent(event);
        Take(event, `${event.filename}\n${ErrorText(error)}`, error);
    }

    /** Takes a rejection of .NET that no code handled. */
    function TakeRejection(event: PromiseRejectionEvent): void {
        Take(event, ErrorText(event.reason), event.reason);
    }

    page.addEventListener("error", TakeError);
    page.addEventListener("unhandledrejection", TakeRejection);
    return () => {
        page.removeEventListener("error", TakeError);
        page.removeEventListener("unhandledrejection", TakeRejection);
    };
}