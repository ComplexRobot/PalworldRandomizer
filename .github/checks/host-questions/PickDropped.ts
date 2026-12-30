import type { Page } from "playwright-core";
import type { FilePicker } from "../../../PalworldRandomizer.DomRenderer/Browser/FilePicker.js";

/** The handle of a file or a folder that Chromium gives a page for a dropped item. */
type DroppedHandle = ReturnType<NonNullable<DataTransferItem["getAsFileSystemHandle"]>>;

declare global {
    /** What the window has in a page of Chromium that asks. */
    interface Window {
        /** The handle of the first item of the last drop, or undefined before one. */
        LastDrop: DroppedHandle | undefined;

        /** The handle that the next dialog gives whose files the browser can remember. */
        NextPick?: DroppedHandle;
    }
}

/**
 * Puts a function in the place of showOpenFilePicker in each document that the page loads from now on, before a script
 * of the app reads it. It gives the file of PickDropped, or else opens the dialog. Does nothing where the browser has
 * no such dialog.
 */
export async function ReplacePicker(page: Page): Promise<void> {
    await page.addInitScript(() => {
        const pick: FilePicker | undefined = window.showOpenFilePicker;

        if (pick === undefined) {
            return;
        }

        addEventListener("drop", event => {
            window.LastDrop = event.dataTransfer?.items[0]?.getAsFileSystemHandle?.();
        }, { capture: true });
        Reflect.set(window, "showOpenFilePicker", async (options: Parameters<FilePicker>[0]) => {
            const next = window.NextPick;
            delete window.NextPick;
            return next === undefined ? pick(options) : [await next];
        });
    });
}

/** Has the next dialog whose files the browser can remember give the file that was dropped on the page last. */
export async function PickDropped(page: Page): Promise<void> {
    await page.evaluate(() => {
        if (window.LastDrop === undefined) {
            throw new Error("No file was dropped on the page.");
        }

        window.NextPick = window.LastDrop;
    });
}