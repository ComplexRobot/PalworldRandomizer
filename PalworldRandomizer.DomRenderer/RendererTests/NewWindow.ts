import type * as jsdom from "jsdom";
import { Jsdom } from "../Notices/Jsdom.ts";

/**
 * Makes the window of a fresh document of the HTML with jsdom. The window draws frames, so that a script gets the calls
 * it asks for before the next frame. Without the address of a site the document has no storage.
 */
export function WindowOf(html: string, url = "about:blank"): jsdom.DOMWindow {
    const jsdomModule = Jsdom();
    return new jsdomModule.JSDOM(html, { pretendToBeVisual: true, url }).window;
}

/** Makes the window of a fresh empty document, as WindowOf does. */
export function NewWindow(url?: string): jsdom.DOMWindow {
    return WindowOf("<!DOCTYPE html>", url);
}