import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, screen } from "@testing-library/react";
import type { GameFileName } from "../Host/GameFileName.js";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import type { TabCommands } from "../Tabs/TabCommands.ts";
import { DiskName } from "./GameFileNames.ts";
import { Settle } from "./TestSettle.ts";
import { StartApp } from "./TestStart.tsx";

/** The button of Setup with the name, and not that of a toast. */
function SetupButton(name: string): HTMLButtonElement {
    const button = screen.getAllByRole<HTMLButtonElement>("button", { name })
        .find(shown => shown.closest(".files-status") !== null);
    Assert.ok(button);
    return button;
}

/** Whether the element has the focus. */
function HasFocus(element: HTMLElement): boolean {
    return document.activeElement === element;
}

/**
 * Starts the app with the files of the last session, for which the browser waits for the permission, and shows Setup
 * with the focus on the button that asks for it. The user gives the permission or dismisses the question.
 */
async function StartOnButton(kept: readonly GameFileName[], isGiven: boolean): Promise<TabCommands> {
    let isAllowed = false;
    const { Tabs: tabs } = await StartApp({
        Files: {
            ReadKept: name => Promise.resolve(kept.includes(name) ? { Text: DiskName(name) } : null),
            Check: () => Promise.resolve(isAllowed ? null : "NeedsPermission"),

            /** Takes the answer of the user. */
            AskPermission() {
                isAllowed = isGiven;
                return Promise.resolve();
            },
        },
    });
    act(() => {
        tabs.OpenSettings();
    });
    act(() => {
        SetupButton("Allow access").focus();
    });
    return tabs;
}

/** Clicks the button that asks for the permission and waits for the answer. */
async function Ask(): Promise<void> {
    act(() => {
        SetupButton("Allow access").click();
    });
    await Settle();
}

AddLayout();
AddPopovers();
afterEach(cleanup);

await test("the focus goes from the button for the permission to that for the test once the user allows", async () => {
    await StartOnButton(["Archive", "Mappings"], true);
    await Ask();
    Assert.ok(screen.queryByRole("button", { name: "Allow access" }) === null);
    Assert.ok(HasFocus(SetupButton("Test again")));
});

await test("the focus goes to the page once the user allows while a box is empty", async () => {
    await StartOnButton(["Archive"], true);
    await Ask();
    Assert.ok(SetupButton("Test again").disabled);
    Assert.ok(HasFocus(screen.getByRole("tabpanel")));
});

await test("the button for the permission has the focus after the user dismissed the question", async () => {
    await StartOnButton(["Archive", "Mappings"], false);
    await Ask();
    Assert.ok(HasFocus(SetupButton("Allow access")));
});

await test("the focus stays on the button for the permission while another tab hides it", async () => {
    const tabs = await StartOnButton(["Archive", "Mappings"], false);
    const moves: string[] = [];
    SetupButton("Test again").addEventListener("focus", () => moves.push("Test again"));
    act(() => {
        tabs.SelectAt(0);
    });
    act(() => {
        tabs.SelectAt(1);
    });
    Assert.deepEqual(moves, []);
    Assert.ok(HasFocus(SetupButton("Allow access")));
});