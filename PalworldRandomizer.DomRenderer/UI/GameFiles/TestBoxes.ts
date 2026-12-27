import Assert from "node:assert/strict";
import { act, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { GameFileName } from "../Host/GameFileName.js";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { DiskName, GameFileNames } from "./GameFileNames.ts";
import { Settle } from "./TestSettle.ts";

/** The name of the button that has the browser ask for the permission to read the files. */
export const AllowButtonName = "Allow access";

/** The name of the button that tests the files in the boxes again. */
export const TestButtonName = "Test again";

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

/** Types the path /a.pak into the box of the archive and /m.usmap into that of the mapping file. */
export async function TypeBothPaths(): Promise<void> {
    await TypePath("Archive", "/a.pak");
    await TypePath("Mappings", "/m.usmap");
}

/** The button with the text that opens a dialog for the file. */
export function DialogButton(name: GameFileName, text = "Choose file"): HTMLElement {
    return screen.getByRole("button", { name: `${text} ${DiskName(name)}` });
}

/** The text of the warning in the box, or null while the box has none. */
export function Warning(name: GameFileName): string | null {
    return Box(name).querySelector(".warning-button")?.getAttribute("aria-label") ?? null;
}

/** What Setup says about the test of the files, or null without a line about it. */
export function Status(): string | null {
    return screen.queryByRole("status")?.textContent ?? null;
}

/** Shows Setup, whose page holds the boxes. */
export function ShowSetup(tabs: ITabCommands): void {
    act(() => {
        tabs.OpenSettings();
    });
}