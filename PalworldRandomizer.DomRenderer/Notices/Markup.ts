import { createRequire } from "node:module";
import type * as jsdomPackage from "jsdom";

/**
 * The document that the HTML or XML text describes. Node.js itself loads jsdom, whose modules import each other in
 * circles that the loader of the TypeScript files breaks.
 */
export function ParseMarkup(text: string, contentType: "text/html" | "text/xml"): Document {
    const jsdom = createRequire(import.meta.url)("jsdom") as typeof jsdomPackage;
    return new jsdom.JSDOM(text, { contentType }).window.document;
}