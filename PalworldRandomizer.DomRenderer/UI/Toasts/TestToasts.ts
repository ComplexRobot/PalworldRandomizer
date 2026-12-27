import Assert from "node:assert/strict";
import { within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";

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

/** The X of the one toast in the element, which is the whole page unless the test names another. */
export function CloseButton(element: HTMLElement = document.body): HTMLElement {
    return within(element).getByRole("button", { name: "Close notification" });
}

/** Closes the toast with the title. */
export async function CloseToast(title: string): Promise<void> {
    await userEvent.click(CloseButton(Toast(title)));
}