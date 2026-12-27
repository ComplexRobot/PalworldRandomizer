/**
 * Adds the splash and the element for the UI to the page, as the shared page holds them. Lets the fonts and each
 * picture count as loaded, since jsdom loads neither, but no picture that waits until it comes into view.
 */
export function AddPageElements(): void {
    const splash = document.createElement("div");
    const mount = document.createElement("div");
    splash.className = "splash";
    mount.id = "app";
    mount.toggleAttribute("inert", true);
    document.body.replaceChildren(splash, mount);
    Object.defineProperty(document, "fonts", { value: { status: "loaded" }, configurable: true });
    Object.defineProperty(HTMLImageElement.prototype, "complete", {
        configurable: true,

        /** Whether the picture counts as loaded. */
        get(this: HTMLImageElement): boolean {
            return this.getAttribute("loading") !== "lazy";
        },
    });
}