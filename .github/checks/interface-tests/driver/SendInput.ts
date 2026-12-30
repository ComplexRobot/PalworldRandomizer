import type { CDPSession, Page } from "playwright-core";
import type { Finger } from "./Finger.ts";
import type { PageInput } from "./PageInput.ts";

/** An input of the mouse or the pen. */
type PointerInput = Extract<PageInput, { readonly IsPen: boolean }>;

/** A turn of the wheel. */
type WheelInput = Extract<PageInput, { readonly Kind: "Wheel" }>;

/** A tap or one step of a finger. */
type FingerInput = Extract<PageInput, { readonly Kind: "Tap" }>
    | Extract<PageInput, { readonly Kind: "FingerDown" | "FingerMove" | "FingerUp" }>;

/** The names of the inputs of the mouse in the DevTools protocol. */
const _mouseTypes = { Move: "mouseMoved", Press: "mousePressed", Release: "mouseReleased" } as const;

/** The button that a move with a held button names in the DevTools protocol, by the number of MouseEvent.buttons. */
const _heldButtons: Readonly<Record<number, "left" | "right" | "middle">> = { 1: "left", 2: "right", 4: "middle" };

/** Sends the input of the mouse or the pen over the DevTools protocol. */
async function SendPointer(session: CDPSession, input: PointerInput): Promise<void> {
    await session.send("Input.dispatchMouseEvent", {
        type: _mouseTypes[input.Kind], x: input.Left, y: input.Top,
        button: input.Button ?? _heldButtons[input.Held] ?? "none", buttons: input.Held, clickCount: input.Clicks,
        modifiers: input.Modifiers, pointerType: input.IsPen ? "pen" : "mouse", force: input.Held === 0 ? 0 : 0.5,
    });
}

/** Sends the input of the mouse as Playwright offers it, without the side buttons and the pen. */
async function SendMouse(page: Page, input: PointerInput): Promise<void> {
    if (input.Kind === "Move") {
        await page.mouse.move(input.Left, input.Top);
        return;
    }

    if (input.IsPen || input.Button === null || input.Button === "back" || input.Button === "forward") {
        throw new Error(`Playwright has no such input in this engine: ${JSON.stringify(input)}`);
    }

    const options: Parameters<Page["mouse"]["down"]> = [{ button: input.Button, clickCount: input.Clicks }];
    await (input.Kind === "Press" ? page.mouse.down(...options) : page.mouse.up(...options));
}

/** Turns the wheel where the pointer is. */
async function SendWheel(page: Page, session: CDPSession | null, input: WheelInput): Promise<void> {
    await (session === null ? page.mouse.wheel(0, input.Down) : session.send("Input.dispatchMouseEvent", {
        type: "mouseWheel", x: input.Left, y: input.Top, deltaX: 0, deltaY: input.Down,
    }));
}

/** Sends a tap or one step of a finger. Playwright itself offers taps alone. */
async function SendFinger(page: Page, finger: Finger | null, input: FingerInput): Promise<void> {
    if (finger === null) {
        if (input.Kind !== "Tap") {
            throw new Error("Playwright moves no finger in this engine.");
        }

        await page.touchscreen.tap(input.Left, input.Top);
        return;
    }

    switch (input.Kind) {
        case "Tap":
            await finger.Tap(input, input.IsSecond);
            break;
        case "FingerDown":
            await finger.Down(input);
            break;
        case "FingerMove":
            await finger.Move(input);
            break;
        case "FingerUp":
            await finger.Up();
            break;
    }
}

/**
 * Sends the input to the page. The session is that of the DevTools protocol, which takes the mouse in Chromium, because
 * Playwright's own mouse there asks the page about each move of a drag, so that a release would overtake the moves.
 */
export async function SendInput(page: Page, session: CDPSession | null, finger: Finger | null,
    input: PageInput): Promise<void> {
    switch (input.Kind) {
        case "Move":
        case "Press":
        case "Release":
            await (session === null ? SendMouse(page, input) : SendPointer(session, input));
            break;
        case "Wheel":
            await SendWheel(page, session, input);
            break;
        case "Tap":
        case "FingerDown":
        case "FingerMove":
        case "FingerUp":
            await SendFinger(page, finger, input);
            break;
        case "KeyDown":
            await page.keyboard.down(input.Key);
            break;
        case "KeyUp":
            await page.keyboard.up(input.Key);
            break;
        case "Text":
            await page.keyboard.insertText(input.Text);
            break;
    }
}