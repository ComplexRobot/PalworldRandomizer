import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { DotNetFailure } from "../Host/DotNetFailure.js";
import type { DotNetState } from "../Host/DotNetState.js";
import type { IDotNetSetup } from "../Host/IDotNetSetup.js";
import { ToastCommands } from "../Toasts/ToastCommands.ts";
import { ToastStack } from "../Toasts/ToastStack.tsx";
import { ShowDotNetSetup } from "./DotNetToasts.ts";

/** Every reason for a failure. */
const _reasons: readonly DotNetFailure[] = ["NoConnection", "BadAnswer", "WrongHash", "FullDisk", "NotSaved"];

/** An installation whose states a test sets, and which counts the tries that the user asked for. */
class PlannedSetup implements IDotNetSetup {
    /** Takes each state. */
    private _changed: ((state: DotNetState) => void) | null = null;

    /** The number of tries that the user asked for. */
    public Retries = 0;

    /** Hands the callback each state. */
    public Watch(changed: (state: DotNetState) => void): void {
        this._changed = changed;
    }

    /** Counts the try. */
    public Retry(): void {
        this.Retries += 1;
    }

    /** Tells the state. */
    public Change(state: DotNetState): void {
        act(() => {
            this._changed?.(state);
        });
    }
}

/** Draws the toasts of an installation. */
function DrawSetup(): PlannedSetup {
    const setup = new PlannedSetup();
    const toasts = new ToastCommands();
    ShowDotNetSetup(setup, toasts, EnglishTexts);
    render(<ToastStack Toasts={toasts} Texts={EnglishTexts} />);
    return setup;
}

/** The titles of the toasts that show, from the top. */
function Titles(): readonly string[] {
    return Array.from(document.querySelectorAll(".toast-title"), title => title.textContent);
}

afterEach(cleanup);

await test("one toast shows how far the download is, and stays without interrupting a screen reader", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const setup = DrawSetup();
    Assert.deepEqual(Titles(), []);
    setup.Change({ Kind: "Installing", Percent: null });
    const bar = screen.getByRole<HTMLProgressElement>("progressbar", { name: "Installing .NET" });
    Assert.equal(bar.hasAttribute("value"), false);
    setup.Change({ Kind: "Installing", Percent: 42 });
    context.mock.timers.tick(60_000);
    Assert.equal(bar.getAttribute("value"), "42");
    Assert.equal(bar.max, 100);
    Assert.ok(screen.getByRole("status").contains(bar));
    Assert.deepEqual(Titles(), ["Installing .NET"]);
});

await test("the end of the installation takes the place of its progress and then leaves", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const setup = DrawSetup();
    setup.Change({ Kind: "Installing", Percent: 100 });
    setup.Change({ Kind: "Installed" });
    Assert.deepEqual(Titles(), [".NET is installed"]);
    Assert.equal(screen.queryByRole("progressbar"), null);
    act(() => {
        context.mock.timers.tick(60_000);
    });
    Assert.deepEqual(Titles(), []);
});

await test("each failure has a text of its own", () => {
    const setup = DrawSetup();
    const shown = _reasons.map(reason => {
        setup.Change({ Kind: "Installing", Percent: null });
        setup.Change({ Kind: "Failed", Reason: reason });
        return screen.getByRole("alert").querySelector(".toast-text")?.textContent;
    });
    Assert.equal(new Set(shown).size, _reasons.length);
    Assert.deepEqual(Titles(), [".NET could not be installed"]);
});

await test("a failure shows also after the user closed the progress, and its button tries again", async () => {
    const setup = DrawSetup();
    setup.Change({ Kind: "Installing", Percent: 10 });
    await userEvent.click(screen.getByRole("button", { name: "Close notification" }));
    setup.Change({ Kind: "Installing", Percent: 11 });
    Assert.deepEqual(Titles(), []);
    setup.Change({ Kind: "Failed", Reason: "NoConnection" });
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    Assert.equal(setup.Retries, 1);
    setup.Change({ Kind: "Installing", Percent: null });
    Assert.deepEqual(Titles(), ["Installing .NET"]);
});