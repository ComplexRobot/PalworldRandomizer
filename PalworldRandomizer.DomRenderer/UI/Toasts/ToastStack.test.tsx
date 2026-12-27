import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { FocusedBox, HasFocus } from "../Shared/TestFocus.ts";
import { TextOf } from "../Texts/Texts.ts";
import type { IToastAction } from "./IToastAction.ts";
import { CloseButton } from "./TestToasts.ts";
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
            toasts.Show({ Title: () => title, Text: () => `${title} text`, Important: true });
        });
    });
    return toasts;
}

/** The stack that is drawn. */
function Stack(): Element {
    const stack = document.querySelector(".toast-stack");
    Assert.ok(stack);
    return stack;
}

/** The texts of the title, the text and the X of each toast that shows, from the top. */
function ToastTexts(): readonly (readonly string[])[] {
    return screen.queryAllByRole("alert").map(toast =>
        Array.from(toast.querySelectorAll(".toast-title, .toast-text, .close-toast"), part => part.textContent));
}

/** The X of the first toast that shows. */
function FirstCloseButton(): HTMLElement {
    const [toast] = screen.getAllByRole("alert");
    Assert.ok(toast);
    return CloseButton(toast);
}

afterEach(cleanup);

await test("a toast shows its title, its text and an X", () => {
    DrawToasts("Title");
    Assert.deepEqual(ToastTexts(), [["Title", "Title text", _closeSymbol]]);
});

await test("the X of the first of two toasts closes it alone", async () => {
    DrawToasts("First", "Second");
    const first = FirstCloseButton();
    await userEvent.click(first);
    Assert.deepEqual(ToastTexts(), [["Second", "Second text", _closeSymbol]]);
});

await test("a screen reader follows the stack before a toast comes, and only an important one interrupts", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const toasts = DrawToasts();
    const stack = Stack();
    Assert.equal(stack.getAttribute("aria-live"), "polite");
    act(() => {
        toasts.Show({ Title: () => "Minor", Text: () => "Text", Important: false });
    });
    Assert.equal(stack.querySelector(".toast-title")?.textContent, "Minor");
    Assert.deepEqual(ToastTexts(), []);
});

await test("a toast that newer ones do not push out has an X too", () => {
    const toasts = DrawToasts("Other");
    act(() => {
        toasts.Show({ Title: () => "Needed", Text: () => "Text", Important: true, StaysOpen: true });
    });
    Assert.deepEqual(ToastTexts(), [["Other", "Other text", _closeSymbol], ["Needed", "Text", _closeSymbol]]);
});

await test("a toast that shows follows the language", () => {
    const toasts = new ToastCommands();
    const { rerender: drawAgain } = render(<ToastStack Toasts={toasts} Texts={{ ...EnglishTexts, Word: "Error" }} />);
    act(() => {
        toasts.Show({ Title: texts => TextOf(texts, "Word"), Text: () => "Text", Important: true });
    });
    Assert.deepEqual(ToastTexts(), [["Error", "Text", _closeSymbol]]);
    drawAgain(<ToastStack Toasts={toasts} Texts={{ ...EnglishTexts, Word: "Fehler" }} />);
    Assert.deepEqual(ToastTexts(), [["Fehler", "Text", _closeSymbol]]);
});

await test("the stack takes the focus from a toast that goes with it, and leaves it elsewhere otherwise", async () => {
    const toasts = DrawToasts("First", "Second", "Third");
    const first = FirstCloseButton();
    first.focus();
    act(() => {
        toasts.Close(2);
    });
    Assert.ok(HasFocus(first));
    await userEvent.keyboard("{Enter}");
    Assert.deepEqual(ToastTexts(), [["Third", "Third text", _closeSymbol]]);
    Assert.ok(HasFocus(Stack()));
});

await test("a click on a button of a toast that then closes leaves the focus where it was", async context => {
    const toasts = DrawToasts("First");
    const action: IToastAction = {
        Name: () => "Close it",

        /** Closes the second toast. */
        Run() {
            toasts.Close(2);
        },
    };
    act(() => {
        toasts.Show({ Title: () => "Second", Text: () => "Text", Important: true, Actions: [action] });
    });
    const box = FocusedBox(context);

    for (const name of ["Close it", "Close notification"]) {
        await userEvent.click(screen.getByRole("button", { name }));
        Assert.ok(HasFocus(box), name);
    }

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
        toasts.Show({ Title: () => "Third", Text: () => "Text", Important: true });
    });
    const shown = screen.getAllByRole("alert");
    Assert.equal(shown.length, 2);
    Assert.ok(shown[0] === second);
});