import type * as jsdom from "jsdom";
import { Jsdom } from "../Notices/Jsdom.ts";

/**
 * Makes the window of a fresh document with jsdom. The window draws frames, so that a script gets the calls it asks for
 * before the next frame.
 */
export function NewWindow(): jsdom.DOMWindow {
    const jsdomModule = Jsdom();
    return new jsdomModule.JSDOM("<!DOCTYPE html>", { pretendToBeVisual: true }).window;
}