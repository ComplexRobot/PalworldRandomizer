import type * as jsdom from "jsdom";
import { Jsdom } from "../Notices/Jsdom.ts";

/**
 * Makes the window of a fresh empty document with jsdom. The window draws frames, so that a script gets the calls it
 * asks for before the next frame. Without the address of a site the document has no storage.
 */
export function NewWindow(url = "about:blank"): jsdom.DOMWindow {
    const jsdomModule = Jsdom();
    return new jsdomModule.JSDOM("<!DOCTYPE html>", { pretendToBeVisual: true, url }).window;
}