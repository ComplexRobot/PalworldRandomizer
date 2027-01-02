import type { Page } from "playwright-core";
import type { MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";
import { PointerPlace } from "./PointerPlace.ts";

/** The copy of files, by the number of the DevTools protocol. */
const _copyOperation = 1;

/** Has Chromium drag the files of the paths over the page as for a drag of the system. */
async function DragInChromium(page: Page, files: readonly string[], isDrop: boolean): Promise<void> {
    const link = await page.context().newCDPSession(page);

    for (const type of ["dragEnter", "dragOver", isDrop ? "drop" : "dragCancel"] as const) {
        await link.send("Input.dispatchDragEvent", {
            type, x: PointerPlace.Left, y: PointerPlace.Top,
            data: { items: [], files: [...files], dragOperationsMask: _copyOperation },
        });
    }

    await link.detach();
}

/**
 * Sends the page the events of a drag. Playwright gives a page of Firefox and WebKit no files in a drag, but in an
 * input, from which the events take them. They are files of the disk, as those of a user. WebKit drops the answer of
 * the page to a drag that a script began, so the answer gets a property that keeps it as in the drag of a user.
 */
async function DragInPage(page: Page, files: readonly string[], isDrop: boolean): Promise<void> {
    const input = await page.evaluateHandle(() => {
        const element = document.createElement("input");
        element.type = "file";
        element.multiple = true;
        return element;
    });
    await input.setInputFiles([...files]);
    await input.evaluate((element, [{ Left: left, Top: top }, types]) => {
        const data = new DataTransfer();
        Array.from(element.files ?? []).forEach(file => {
            data.items.add(file);
        });
        Object.defineProperty(data, "dropEffect", { value: "none", writable: true });
        types.forEach(type => {
            document.elementFromPoint(left, top)?.dispatchEvent(new DragEvent(type,
                { bubbles: true, cancelable: true, clientX: left, clientY: top, dataTransfer: data }));
        });
    }, [PointerPlace, ["dragenter", "dragover", ...isDrop ? ["drop"] : []]] as const);
}

/** Drags the files of the paths over the page, and drops them there if isDrop. */
export async function DragFiles(page: Page, system: MadeUpSystem, files: readonly string[],
    isDrop: boolean): Promise<void> {
    await (system === "Chromium" ? DragInChromium : DragInPage)(page, files, isDrop);
}

/** Sends the page the event with which a drag leaves it. */
export async function LeavePage(page: Page): Promise<void> {
    await page.evaluate(({ Left: left, Top: top }) => {
        const data = new DataTransfer();
        data.items.add(new File([], "Dragged"));
        document.elementFromPoint(left, top)?.dispatchEvent(
            new DragEvent("dragleave", { bubbles: true, dataTransfer: data }));
    }, PointerPlace);
}