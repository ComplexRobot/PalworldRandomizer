import { createRequire } from "node:module";
import type * as jsdom from "jsdom";

/**
 * Makes the window of a fresh document with jsdom, which the require of Node.js loads. jiti, which loads the tests,
 * would evaluate the CommonJS files of jsdom itself and break the circular requires among them. The window draws
 * frames, so that a script gets the calls it asks for before the next frame.
 */
export function NewWindow(): jsdom.DOMWindow {
    const jsdomModule = createRequire(import.meta.url)("jsdom") as typeof jsdom;
    return new jsdomModule.JSDOM("<!DOCTYPE html>", { pretendToBeVisual: true }).window;
}