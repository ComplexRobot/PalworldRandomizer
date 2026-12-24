import { Jsdom } from "./Jsdom.ts";

/** The document that the HTML or XML text describes. */
export function ParseMarkup(text: string, contentType: "text/html" | "text/xml"): Document {
    const jsdom = Jsdom();
    return new jsdom.JSDOM(text, { contentType }).window.document;
}