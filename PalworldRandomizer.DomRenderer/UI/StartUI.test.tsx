import Assert from "node:assert/strict";
import { mock, test } from "node:test";
import { act, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { IUIHost } from "./Host/IUIHost.js";
import { AddPopovers } from "./PopUps/TestPopovers.ts";
import { SettingsKey } from "./Settings/PageStorage.ts";
import { SavedText } from "./Settings/TestSettings.ts";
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

/** Makes the host of the browser, which adds each error that the UI reports to the list. */
function HostWith(errors: string[]): IUIHost {
    return {
        Window: null,
        DotNet: null,
        Settings: null,

        /** Adds the text to the list. */
        ReportError(text) {
            errors.push(text);
        },
    };
}

/** Starts the UI in the page as the browser's host does, and returns the list of the errors that it reports. */
async function StartInPage(): Promise<readonly string[]> {
    const errors: string[] = [];
    AddPageElements();
    await act(() => StartUI(HostWith(errors)));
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

await test("the start in a page without the element for the UI fails with an error that names it", async () => {
    await Assert.rejects(StartUI(HostWith([])), /#app/);
});

AddPopovers();
window.localStorage.setItem(SettingsKey, SavedText("fr"));

/** The errors that the UI, which started once for all tests, reported to the host. */
const _errors = await StartInPage();

await test("the splash closes once the whole UI shows, and the UI then takes input", () => {
    Assert.equal(document.querySelector(".splash")?.classList.contains("splash-close"), true);
    Assert.equal(document.querySelector("#app")?.hasAttribute("inert"), false);
    Assert.equal(screen.getAllByRole("tab").length, 1);
});

await test("the tab and the search box have the texts of the language file", () => {
    Assert.equal(document.querySelector(".tab-title")?.textContent, "New Tab");
    Assert.equal(screen.getByRole("textbox").getAttribute("aria-label"), "Search pages");
});

await test("a shortcut acts and is canceled, and another key is not", () => {
    Assert.equal(KeepsDefault(Press("t")), false);
    Assert.equal(screen.getAllByRole("tab").length, 2);
    Assert.equal(KeepsDefault(Press("c")), true);
});

await test("a key of back and a side button of the mouse keep their default with no way back", () => {
    const options: EventInit = { bubbles: true, cancelable: true };
    Assert.equal(KeepsDefault(new KeyboardEvent("keydown", { code: "ArrowLeft", altKey: true, ...options })), true);
    Assert.equal(KeepsDefault(new MouseEvent("mousedown", { button: 3, ...options })), true);
    Assert.equal(KeepsDefault(new MouseEvent("mouseup", { button: 3, ...options })), true);
});

await test("a drop that no part of the UI takes is canceled", () => {
    const drop = new MouseEvent("drop", { bubbles: true, cancelable: true });
    Object.defineProperty(drop, "dataTransfer", { value: null });
    Assert.equal(KeepsDefault(drop), false);
});

await test("the text of a key with Control is dropped, and that of a plain key is not", () => {
    KeepsDefault(Press("q"));
    Assert.equal(KeepsDefault(TypedText("q")), false);
    KeepsDefault(Press("x", false));
    Assert.equal(KeepsDefault(TypedText("x")), true);
});

await test("Escape, Down and Up in the search box with no list open keep their default", () => {
    ["Escape", "ArrowDown", "ArrowUp"].forEach(key => {
        const press = new KeyboardEvent("keydown", { key, code: key, bubbles: true, cancelable: true });
        Assert.equal(KeepsDefault(press), true, key);
    });
});

await test("a key that an input method takes is no shortcut", () => {
    Assert.equal(KeepsDefault(Press("t", true, true)), true);
    Assert.equal(screen.getAllByRole("tab").length, 2);
});

await test("the host gets the text of an error that no code handles, and a toast shows its message", () => {
    Assert.equal(screen.queryByRole("alert"), null);
    act(() => {
        window.dispatchEvent(new ErrorEvent("error", { error: new Error("planted"), message: "planted" }));
    });
    Assert.equal(_errors.length, 1);
    Assert.match(_errors[0] ?? "", /^Error: planted/);
    const toast = screen.getByRole("alert");
    Assert.equal(toast.querySelector(".toast-title")?.textContent, "Something went wrong");
    Assert.equal(toast.querySelector(".toast-text")?.textContent, "planted");
});

await test("the UI starts in the language that the page saved, and saves a choice", async () => {
    Assert.equal(ButtonFlag(), "Assets/Pictures/Flags/FR.png");
    await userEvent.click(screen.getByText("Deutsch"));
    Assert.equal(ButtonFlag(), "Assets/Pictures/Flags/DE.png");
    Assert.equal(window.localStorage.getItem(SettingsKey), SavedText("de"));
});

await test("the host gets the error of a write that the browser refuses, and the choice stays", async () => {
    const reported = _errors.length;
    const refused = mock.method(window.Storage.prototype, "setItem", () => {
        throw new Error("refused");
    });
    await userEvent.click(screen.getByText("Italiano"));
    refused.mock.restore();
    Assert.equal(ButtonFlag(), "Assets/Pictures/Flags/IT.png");
    Assert.equal(_errors.length, reported + 1);
    Assert.match(_errors.at(-1) ?? "", /^Error: refused/);
});