import Assert from "node:assert/strict";
import { test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
import type * as jsdom from "jsdom";
import { NewWindow } from "../RendererTests/NewWindow.ts";
import { PageZoom } from "./PageZoom.ts";

/**
 * Lets the keys of the window change the size of its page. Its web view adds each scale that it is told to the list and
 * then ends as given, by default at once.
 */
function Attach(window: jsdom.DOMWindow, told: number[], end: () => Promise<void> = () => Promise.resolve(),
    fail: (error: unknown) => void = Assert.ifError): void {
    new PageZoom({
        /** Adds the scale to the list. */
        setZoom(scale) {
            told.push(scale);
            return end();
        },
    }, window.document).Attach(fail);
}

/** Presses the key with Control in the window and tells whether the web view would still do what it does on it. */
function KeepsDefault(window: jsdom.DOMWindow, key: string): boolean {
    return window.document.body.dispatchEvent(
        new window.KeyboardEvent("keydown", { key, ctrlKey: true, bubbles: true, cancelable: true }));
}

/** The scale that the style sheets of the window read. */
function SheetScale(window: jsdom.DOMWindow): string {
    return window.document.documentElement.style.getPropertyValue("--page-scale");
}

await test("the page starts at its normal size, and each key changes the web view and the style sheets", async () => {
    const window = NewWindow();
    const told: number[] = [];
    Attach(window, told);
    await NextTurn();
    Assert.equal(SheetScale(window), "1");
    Assert.equal(KeepsDefault(window, "="), false);
    await NextTurn();
    Assert.equal(SheetScale(window), "1.1");
    Assert.equal(KeepsDefault(window, "a"), true);
    await NextTurn();
    Assert.deepEqual(told, [1, 1.1]);
});

await test("a key that did something else leaves the size alone", async () => {
    const window = NewWindow();
    const told: number[] = [];
    window.document.addEventListener("keydown", event => {
        event.preventDefault();
    }, true);
    Attach(window, told);
    KeepsDefault(window, "=");
    await NextTurn();
    Assert.deepEqual(told, [1]);
});

await test("keys pressed while the web view changes its size end in one change to the last scale", async () => {
    const window = NewWindow();
    const told: number[] = [];
    const { promise: changed, resolve: change } = Promise.withResolvers<undefined>();
    Attach(window, told, () => changed);
    ["=", "=", "="].forEach(key => {
        KeepsDefault(window, key);
    });
    Assert.deepEqual(told, [1]);
    change(undefined);
    await NextTurn();
    Assert.deepEqual(told, [1, 1.5]);
});

await test("an error of the web view goes to the host, and the next key tries again", async () => {
    const window = NewWindow();
    const told: number[] = [];
    const errors: unknown[] = [];
    Attach(window, told, () => told.length === 1 ? Promise.reject(new Error("refused")) : Promise.resolve(), error => {
        errors.push(error);
    });
    await NextTurn();
    Assert.equal(errors.length, 1);
    KeepsDefault(window, "-");
    await NextTurn();
    Assert.deepEqual(told, [1, 0.9]);
});