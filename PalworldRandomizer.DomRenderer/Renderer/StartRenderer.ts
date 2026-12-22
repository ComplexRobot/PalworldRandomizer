import { type Report, ReportWriter } from "../Wire/ReportWriter.ts";
import { ControlAppliers } from "./ControlAppliers.ts";
import { CoreAppliers } from "./CoreAppliers.ts";
import { DomRenderer } from "./DomRenderer.ts";
import { ErrorText } from "./ErrorText.ts";
import { InputCapture } from "./InputCapture.ts";
import type { OperationAppliers } from "./OperationAppliers.ts";
import type { RendererStart } from "./RendererHost.js";
import { CloseSplash } from "./Splash.ts";
import { StripAppliers } from "./StripAppliers.ts";

/** The selector of the mount element of the shared page, which holds the windows that the renderer draws. */
const _mountSelector = "#app";

/** The selector of the splash of the shared page, which covers the page until the whole UI is loaded. */
const _splashSelector = ".splash";

/** The appliers of the renderer: those of the core, the controls and the tab strips. */
export const RendererAppliers: OperationAppliers = { ...CoreAppliers, ...ControlAppliers, ...StripAppliers };

/** The window that shows the document, which must exist. */
function RequiredView(document: Document): Window & typeof globalThis {
    const view = document.defaultView;

    if (view === null) {
        throw new Error("The document of the page has no window");
    }

    return view;
}

/** The HTML element of the document that the selector finds, which must exist. */
function RequiredElement(document: Document, selector: string): HTMLElement {
    const element = document.querySelector(selector);

    if (!(element instanceof RequiredView(document).HTMLElement)) {
        throw new Error(`The page holds no element ${selector}`);
    }

    return element;
}

/**
 * Starts the renderer in the document of the shared page: it draws each update into the mount element, captures the
 * input of the whole document and closes the splash once the UI of the first update is loaded. Hands the bridge each
 * report, of the drawn nodes and of the input alike, numbered in one order, and the text of each error of an update,
 * which leaves the splash as it was, and of a script of the page.
 */
export const StartRenderer: RendererStart = (document, bridge) => {
    const view = RequiredView(document);
    const mount = RequiredElement(document, _mountSelector);
    const splash = RequiredElement(document, _splashSelector);
    const writer = new ReportWriter();
    /** Sends presentation the report as the next report message. */
    const send = (report: Report): void => {
        bridge.Send(writer.Write(report));
    };
    const renderer = new DomRenderer(mount, RendererAppliers, new InputCapture(document, send), send);
    /** Hands the bridge the text of the error. */
    const fail = (error: unknown): void => {
        bridge.Fail(ErrorText(error));
    };
    let isDrawn = false;
    view.addEventListener("error", event => {
        fail(event.error ?? event.message);
    });
    view.addEventListener("unhandledrejection", event => {
        fail(event.reason);
    });
    return message => {
        try {
            renderer.Apply(message);
        } catch (error: unknown) {
            fail(error);
            return;
        }

        if (!isDrawn) {
            isDrawn = true;
            CloseSplash(view, mount, splash).catch(fail);
        }
    };
};