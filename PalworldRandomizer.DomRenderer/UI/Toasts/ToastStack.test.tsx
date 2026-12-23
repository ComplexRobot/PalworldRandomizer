import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { ToastCommands } from "./ToastCommands.ts";
import { ToastStack } from "./ToastStack.tsx";

/** The character of the X of a toast. */
const _closeSymbol = "\uF369";

/** Draws the stack, and then shows an important toast with each of the titles. */
function DrawToasts(...titles: readonly string[]): ToastCommands {
    const toasts = new ToastCommands();
    render(<ToastStack Toasts={toasts} Texts={EnglishTexts} />);
    act(() => {
        titles.forEach(title => {
            toasts.Show({ Title: title, Text: `${title} text`, Important: true });
        });
    });
    return toasts;
}

/** The texts of the title, the text and the X of each toast that shows, from the top. */
function ToastTexts(): readonly (readonly string[])[] {
    return screen.queryAllByRole("alert").map(toast =>
        Array.from(toast.querySelectorAll(".toast-title, .toast-text, .close-toast"), part => part.textContent));
}

afterEach(cleanup);

await test("a toast shows its title, its text and an X", () => {
    DrawToasts("Title");
    Assert.deepEqual(ToastTexts(), [["Title", "Title text", _closeSymbol]]);
});

await test("the X of the first of two toasts closes it alone", async () => {
    DrawToasts("First", "Second");
    const [first] = screen.getAllByRole("button", { name: "Close notification" });
    Assert.ok(first);
    await userEvent.click(first);
    Assert.deepEqual(ToastTexts(), [["Second", "Second text", _closeSymbol]]);
});

await test("a toast that is not important does not interrupt a screen reader", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const toasts = DrawToasts();
    act(() => {
        toasts.Show({ Title: "Minor", Text: "Text", Important: false });
    });
    Assert.equal(screen.getByRole("status").querySelector(".toast-title")?.textContent, "Minor");
    Assert.deepEqual(ToastTexts(), []);
});

await test("a toast that stays keeps its element when the one above it closes and another one comes", () => {
    const toasts = DrawToasts("First", "Second");
    const second = screen.getAllByRole("alert").at(-1);
    Assert.ok(second);
    act(() => {
        toasts.Close(1);
    });
    act(() => {
        toasts.Show({ Title: "Third", Text: "Text", Important: true });
    });
    const shown = screen.getAllByRole("alert");
    Assert.equal(shown.length, 2);
    Assert.ok(shown[0] === second);
});