import { writeFileSync } from "node:fs";
import { mkdir } from "node:fs/promises";
import Path from "node:path";
import { Within } from "../../host-questions/Within.ts";
import { InWords } from "../driver/InWords.ts";
import { RunIntoFile } from "../driver/RunIntoFile.ts";
import { ScreenCapture } from "../mac/ScreenCapture.ts";
import type { SafariStage } from "./SafariStage.ts";

/** The folder that tests.yml uploads. */
const _folder = Path.resolve(".build", "safari-state");

/** How many characters of the HTML of the part with the keys count. */
const _partLength = 500;

/** The most milliseconds that SaveFailedPage takes. */
export const SaveLimit = 3000;

/**
 * What the page says of itself: its address, whether it has the keys and shows, the first characters of its part with
 * the keys, as many as the length says, and its HTML.
 */
function LookAtPage(length: number): readonly string[] {
    return [location.href, document.hasFocus() ? "has the keys" : "without the keys", document.visibilityState,
        document.activeElement?.outerHTML.slice(0, length) ?? "", document.documentElement.outerHTML];
}

/** Does the act, and only tells when it fails. */
async function Try(what: string, act: () => Promise<void>): Promise<void> {
    try {
        await act();
    } catch (error: unknown) {
        const [reason = ""] = InWords(error).split("\n");
        console.log(`::warning::Not saved after a failure in Safari: ${what}: ${reason}`);
    }
}

/**
 * Saves a picture of the screen and what the page says of itself after a failed try, in files with the label. It never
 * fails, and changes the result of no check.
 */
export async function SaveFailedPage(stage: SafariStage, label: string): Promise<void> {
    await Try("the folder", async () => {
        await mkdir(_folder, { recursive: true });
    });
    await Promise.all([
        Try("the picture", () => RunIntoFile(ScreenCapture(`${label}.png`), _folder,
            Path.join(_folder, `${label}-picture.txt`), AbortSignal.timeout(SaveLimit))),
        Try("the page", async () => {
            const told = await Within("the state of the page", stage.App.Page(LookAtPage, _partLength),
                SaveLimit);
            writeFileSync(Path.join(_folder, `${label}-page.txt`), told.join("\n\n"));
        }),
    ]);
}