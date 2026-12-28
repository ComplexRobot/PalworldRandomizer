import type * as jsdom from "jsdom";

/** Gives the elements of the window checkVisibility, which jsdom lacks, by the attributes hidden and style. */
export function AddCheckVisibility(page: jsdom.DOMWindow): void {
    Object.defineProperty(page.Element.prototype, "checkVisibility", {
        /** Whether neither the element nor one around it is hidden, by its style only if the options ask for it. */
        value(this: Element, options: CheckVisibilityOptions): boolean {
            const selector = options.visibilityProperty === true ? "[hidden], [style*=hidden]" : "[hidden]";
            return this.closest(selector) === null;
        },
    });
}