import { ControlAppliers } from "./ControlAppliers.ts";
import { CoreAppliers } from "./CoreAppliers.ts";
import { DomRenderer } from "./DomRenderer.ts";
import { InputCapture } from "./InputCapture.ts";
import type { OperationAppliers } from "./OperationAppliers.ts";
import type { RendererStart } from "./RendererHost.js";
import { StripAppliers } from "./StripAppliers.ts";

/** The selector of the mount element of the shared page, which holds the windows that the renderer draws. */
const _mountSelector = "#app";

/** The selector of the splash of the shared page, which covers the page until the renderer applied an update. */
const _splashSelector = ".splash";

/** The class that closes the splash. */
const _splashCloseClass = "splash-close";

/** The appliers of the renderer: those of the core, the controls and the tab strips. */
export const RendererAppliers: OperationAppliers = { ...CoreAppliers, ...ControlAppliers, ...StripAppliers };

/** The HTML element of the document that the selector finds, which must exist. */
function RequiredElement(document: Document, selector: string): HTMLElement {
    const element = document.querySelector(selector);
    const view = document.defaultView;

    if (view === null || !(element instanceof view.HTMLElement)) {
        throw new Error(`The page holds no element ${selector}`);
    }

    return element;
}

/**
 * Starts the renderer in the document of the shared page: it draws each update into the mount element, captures the
 * input of the whole document and closes the splash once it applied an update. Hands the bridge each report, each query
 * and each error of an update, which leaves the splash as it was, and of a script of the page.
 */
export const StartRenderer: RendererStart = (document, bridge) => {
    const renderer = new DomRenderer(RequiredElement(document, _mountSelector), RendererAppliers, message => {
        bridge.Send(message);
    });
    const splash = RequiredElement(document, _splashSelector);
    new InputCapture(document, message => bridge.Ask(message));
    document.defaultView?.addEventListener("error", event => {
        bridge.Fail(event.error ?? event.message);
    });
    return message => {
        try {
            renderer.Apply(message);
        } catch (error: unknown) {
            bridge.Fail(error);
            return;
        }

        splash.classList.add(_splashCloseClass);
    };
};