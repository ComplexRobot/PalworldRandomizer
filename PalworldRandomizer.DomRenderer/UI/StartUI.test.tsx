import Assert from "node:assert/strict";
import { mock, test, type TestContext } from "node:test";
import { act, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { TestHost } from "./Host/TestHost.ts";
import { AddPopovers } from "./PopUps/TestPopovers.ts";
import { SettingsKey } from "./Settings/PageStorage.ts";
import { MemoryStorage, SavedText } from "./Settings/TestSettings.ts";
import { BackButton } from "./Shared/MouseButtons.ts";
import { AddLayout } from "./Shared/TestLayout.ts";
import { StartUI } from "./StartUI.tsx";

/**
 * Adds the splash and the element for the UI to the page, as the shared page holds them. Lets the fonts and each
 * picture count as loaded, since jsdom loads neither, but no picture that waits until it comes into view.
 */
function AddPageElements(): void {
    const splash = document.createElement("div");
    const mount = document.createElement("div");
    splash.className = "splash";
    mount.id = "app";
    mount.toggleAttribute("inert", true);
    document.body.replaceChildren(splash, mount);
    Object.defineProperty(document, "fonts", { value: { status: "loaded" } });
    Object.defineProperty(HTMLImageElement.prototype, "complete", {
        /** Whether the picture counts as loaded. */
        get(this: HTMLImageElement): boolean {
            return this.getAttribute("loading") !== "lazy";
        },
    });
}

/**
 * Starts the UI in the page as the browser's host does, with French as the saved language, and returns the list of the
 * errors that it reports.
 */
async function StartInPage(): Promise<readonly string[]> {
    const errors: string[] = [];
    AddLayout();
    AddPopovers();
    window.localStorage.setItem(SettingsKey, SavedText("fr"));
    AddPageElements();
    await act(() => StartUI(TestHost({ ReportError: text => errors.push(text) })));
    return errors;
}

/** Dispatches the event on the search box and tells whether the browser would still do what it does on it. */
function KeepsDefault(event: Event): boolean {
    let kept = false;
    act(() => {
        kept = screen.getByRole("textbox").dispatchEvent(event);
    });
    return kept;
}

/** The press of the letter key, with Control unless told otherwise. */
function Press(letter: string, ctrlKey = true, isComposing = false): Event {
    const code = `Key${letter.toUpperCase()}`;
    return new KeyboardEvent("keydown", { key: letter, code, ctrlKey, isComposing, bubbles: true, cancelable: true });
}

/** The event that adds the typed character to the search box. */
function TypedText(character: string): Event {
    return new InputEvent("beforeinput", { inputType: "insertText", data: character, bubbles: true, cancelable: true });
}

/** The address of the flag on the language button. */
function ButtonFlag(): string | null | undefined {
    return screen.getByRole("button", { name: "Language" }).querySelector("img")?.getAttribute("src");
}

/** The number of open tabs. */
function TabCount(): number {
    return screen.getAllByRole("tab").length;
}

/** Tests what the started UI shows. */
async function TestStart(context: TestContext): Promise<void> {
    await context.test("the splash closes once the whole UI shows, and the UI then takes input", () => {
        Assert.equal(document.querySelector(".splash")?.classList.contains("splash-close"), true);
        Assert.equal(document.querySelector("#app")?.hasAttribute("inert"), false);
        Assert.equal(TabCount(), 1);
    });

    await context.test("the tab and the search box have the texts of the language file", () => {
        Assert.equal(document.querySelector(".tab-title")?.textContent, "New Tab");
        Assert.equal(screen.getByRole("textbox").getAttribute("aria-label"), "Search pages");
    });
}

/** Tests what the started UI does with keys, the mouse and drops. */
async function TestInput(context: TestContext): Promise<void> {
    await context.test("a shortcut acts and is canceled, and another key is not", () => {
        const count = TabCount();
        Assert.equal(KeepsDefault(Press("t")), false);
        Assert.equal(TabCount(), count + 1);
        Assert.equal(KeepsDefault(Press("c")), true);
    });

    await context.test("a held Enter on the plus adds one tab", async () => {
        const count = TabCount();
        screen.getByRole("button", { name: "New tab" }).focus();
        await userEvent.keyboard("{Enter>3/}");
        Assert.equal(TabCount(), count + 1);
    });

    await context.test("a key of back and a side button of the mouse keep their default with no way back", () => {
        const options: EventInit = { bubbles: true, cancelable: true };
        Assert.equal(KeepsDefault(new KeyboardEvent("keydown", { code: "ArrowLeft", altKey: true, ...options })), true);
        Assert.equal(KeepsDefault(new MouseEvent("mousedown", { button: BackButton, ...options })), true);
        Assert.equal(KeepsDefault(new MouseEvent("mouseup", { button: BackButton, ...options })), true);
    });

    await context.test("a drop that no part of the UI takes is canceled", () => {
        const drop = new MouseEvent("drop", { bubbles: true, cancelable: true });
        Object.defineProperty(drop, "dataTransfer", { value: null });
        Assert.equal(KeepsDefault(drop), false);
    });

    await context.test("the text of a key with Control is dropped, and that of a plain key is not", () => {
        KeepsDefault(Press("q"));
        Assert.equal(KeepsDefault(TypedText("q")), false);
        KeepsDefault(Press("x", false));
        Assert.equal(KeepsDefault(TypedText("x")), true);
    });

    await context.test("Escape, Down and Up in the search box with no list open keep their default", () => {
        ["Escape", "ArrowDown", "ArrowUp"].forEach(key => {
            const press = new KeyboardEvent("keydown", { key, code: key, bubbles: true, cancelable: true });
            Assert.equal(KeepsDefault(press), true, key);
        });
    });

    await context.test("a key that an input method takes is no shortcut", () => {
        const count = TabCount();
        Assert.equal(KeepsDefault(Press("t", true, true)), true);
        Assert.equal(TabCount(), count);
    });
}

/** Tests how the started UI keeps the language and reports errors to the host, which adds them to the list. */
async function TestReports(context: TestContext, errors: readonly string[]): Promise<void> {
    await context.test("the host gets the text of an error that no code handles, and a toast shows its message", () => {
        Assert.ok(screen.queryByRole("alert") === null);
        act(() => {
            window.dispatchEvent(new window.ErrorEvent("error", { error: new Error("planted"), message: "planted" }));
        });
        Assert.equal(errors.length, 1);
        Assert.match(errors[0] ?? "", /^Error: planted/);
        const toast = screen.getByRole("alert");
        Assert.equal(toast.querySelector(".toast-title")?.textContent, "Something went wrong");
        Assert.equal(toast.querySelector(".toast-text")?.textContent, "planted");
    });

    await context.test("the UI starts in the language that the page saved, and saves a choice", async () => {
        Assert.equal(ButtonFlag(), "Assets/Pictures/Flags/FR.png");
        await userEvent.click(screen.getByText("Deutsch"));
        Assert.equal(ButtonFlag(), "Assets/Pictures/Flags/DE.png");
        Assert.equal(window.localStorage.getItem(SettingsKey), SavedText("de"));
    });

    await context.test("the host gets the error of a refused write, and the choice stays", async () => {
        const reported = errors.length;
        const refused = mock.method(window.Storage.prototype, "setItem", () => {
            throw new Error("refused");
        });
        await userEvent.click(screen.getByText("Italiano"));
        refused.mock.restore();
        Assert.equal(ButtonFlag(), "Assets/Pictures/Flags/IT.png");
        Assert.equal(errors.length, reported + 1);
        Assert.match(errors.at(-1) ?? "", /^Error: refused/);
    });
}

await test("the start in a page without the element for the UI fails with an error that names it", async () => {
    await Assert.rejects(StartUI(TestHost({ ReportError: () => undefined })), /#app/);
});

await test("the host gets an error that the page meets before the settings are read", async () => {
    const errors: string[] = [];
    const { promise: saved, resolve: read } = Promise.withResolvers<string | null>();
    const started = StartUI(TestHost({
        Settings: { ...MemoryStorage(), Read: () => saved },
        ReportError: text => errors.push(text),
    }));
    window.dispatchEvent(new window.ErrorEvent("error", { error: new Error("early"), message: "early" }));
    read(null);
    await Assert.rejects(started, /#app/);
    Assert.equal(errors.length, 1);
    Assert.match(errors[0] ?? "", /^Error: early/);
});

await test("the UI that started in the page", async context => {
    const errors = await StartInPage();
    await TestStart(context);
    await TestInput(context);
    Assert.deepEqual(errors, []);
    await TestReports(context, errors);
});