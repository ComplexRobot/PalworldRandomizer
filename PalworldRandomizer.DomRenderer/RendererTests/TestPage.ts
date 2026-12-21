import Assert from "node:assert/strict";
import type * as jsdom from "jsdom";
import { ControlAppliers } from "../Renderer/ControlAppliers.ts";
import { CoreAppliers } from "../Renderer/CoreAppliers.ts";
import { DomRenderer } from "../Renderer/DomRenderer.ts";
import type { OperationAppliers } from "../Renderer/OperationAppliers.ts";
import { StripAppliers } from "../Renderer/StripAppliers.ts";
import { NewWindow } from "./NewWindow.ts";

/** The pointer button that a plain press uses, the primary one. */
export const PrimaryButton = 0;

/** The appliers of the renderer: those of the core, the controls and the tab strips. */
const _appliers: OperationAppliers = { ...CoreAppliers, ...ControlAppliers, ...StripAppliers };

/** The text of an update message with the sequence and the operations. */
export function Update(sequence: number, operations: readonly unknown[]): string {
    return JSON.stringify({ Kind: "Update", Version: 1, Sequence: sequence, Operations: operations });
}

/** The messages of the reports, numbered from 1 up in their order. */
export function Messages(reports: readonly unknown[]): readonly unknown[] {
    return reports.map((report, index) => ({ Kind: "Report", Version: 1, Sequence: index + 1, Report: report }));
}

/** A renderer that draws into the body of a fresh document, with the report messages that it sends. */
export class Page {
    /** The window of the document. */
    public readonly Window: jsdom.DOMWindow;

    /** The body of the document, which holds the windows of the renderer. */
    public readonly Body: HTMLElement;

    /** The report messages that the renderer sent, in their order. */
    public readonly Sent: string[] = [];

    /** The renderer. */
    public readonly Renderer: DomRenderer;

    /** The sequence of the last update that the renderer applied. */
    private _sequence = 0;

    /** Makes the renderer in the document of the window, and applies the first update with the operations. */
    public constructor(operations: readonly unknown[], window: jsdom.DOMWindow = NewWindow()) {
        this.Window = window;
        this.Body = this.Window.document.body;
        this.Renderer = new DomRenderer(this.Body, _appliers, message => {
            this.Sent.push(message);
        });
        this.Apply(operations);
    }

    /** Applies the next update with the operations. */
    public Apply(operations: readonly unknown[]): void {
        this.Renderer.Apply(Update(this._sequence + 1, operations));
        this._sequence++;
    }

    /** The first element in the body that the selector finds, which must exist. */
    public Find(selector: string): Element {
        const element = this.Body.querySelector(selector);
        Assert.ok(element, `${selector} finds no element`);
        return element;
    }

    /** The first button in the body, which must exist. */
    public Button(): HTMLButtonElement {
        const button = this.Body.querySelector("button");
        Assert.ok(button, "The body holds no button");
        return button;
    }

    /** The messages that the renderer sent, read as JSON, in their order. */
    public Reports(): readonly unknown[] {
        return this.Sent.map((message): unknown => JSON.parse(message));
    }

    /** An observer that records each change of the elements, attributes and texts in the body from now on. */
    public Observe(): MutationObserver {
        const observer = new this.Window.MutationObserver(() => undefined);
        observer.observe(this.Body, { subtree: true, childList: true, attributes: true, characterData: true });
        return observer;
    }
}