import Assert from "node:assert/strict";
import { screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { GameFileName } from "../Host/GameFileName.js";
import { DiskName, GameFileNames } from "./GameFileNames.ts";
import { Settle } from "./TestSettle.ts";

/** The text box of the file on the page that shows. */
export function TextBox(name: GameFileName): HTMLTextAreaElement {
    return screen.getByRole<HTMLTextAreaElement>("textbox", { name: DiskName(name) });
}

/** The box of the file on the page that shows, with its text box and its buttons. */
export function Box(name: GameFileName): HTMLElement {
    const box = TextBox(name).closest<HTMLElement>("[data-game-file]");
    Assert.ok(box);
    return box;
}

/** The files whose boxes have the attribute set. */
export function Marked(attribute: "data-needed" | "data-dragged-over"): readonly GameFileName[] {
    return GameFileNames.filter(name => Box(name).getAttribute(attribute) === "true");
}

/** Replaces the text of the box by the typed one and presses Enter. */
export async function TypePath(name: GameFileName, path: string): Promise<void> {
    await userEvent.clear(TextBox(name));
    await userEvent.type(TextBox(name), `${path}{Enter}`);
    await Settle();
}

/** The text of the warning in the box, or null while the box has none. */
export function Warning(name: GameFileName): string | null {
    return Box(name).querySelector(".warning-button")?.getAttribute("aria-label") ?? null;
}

/** What Setup says about the test of the files, or null without a line about it. */
export function Status(): string | null {
    return screen.queryByRole("status")?.textContent ?? null;
}

/** The titles of the toasts that show, from the top. */
export function ToastTitles(): readonly string[] {
    return Array.from(document.querySelectorAll(".toast-title"), title => title.textContent);
}

/** The toast with the title. */
function Toast(title: string): HTMLElement {
    const toast = Array.from(document.querySelectorAll<HTMLElement>(".toast"))
        .find(shown => shown.querySelector(".toast-title")?.textContent === title);
    Assert.ok(toast);
    return toast;
}

/** The text of the toast with the title. */
export function ToastText(title: string): string | null | undefined {
    return Toast(title).querySelector(".toast-text")?.textContent;
}

/** Closes the toast with the title. */
export async function CloseToast(title: string): Promise<void> {
    await userEvent.click(within(Toast(title)).getByRole("button", { name: "Close notification" }));
}

/** The titles of the open tabs, with a star after that of the selected one. */
export function TabTitles(): readonly string[] {
    return screen.getAllByRole("tab")
        .map(tab => `${tab.querySelector(".tab-title")?.textContent ?? ""}${tab.ariaSelected === "true" ? "*" : ""}`);
}