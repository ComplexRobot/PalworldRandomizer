import type { App } from "../driver/App.ts";

/** What the message and the error log say about a page that does not answer the host. */
export const NoAnswer = "Palworld Randomizer does not respond.";

/** Has the page count its answers to the host, which asks every few seconds whether the page still runs. */
export async function CountAnswers(app: App): Promise<void> {
    await app.System.EvaluateInApp(`const handler = __TAURI_INTERNALS__.transformCallback(() => {
        const { dataset } = document.documentElement;
        dataset.answers = String(Number(dataset.answers ?? 0) + 1);
    });
    await __TAURI_INTERNALS__.invoke("plugin:event|listen",
        { event: "PageAnswered", target: { kind: "Any" }, handler });
    return "";`);
}

/** Waits for two more answers, of which the last one belongs to a question that came after the call. */
export async function WaitForAnswers(app: App, limit: number): Promise<void> {
    const before = await app.Page(() => Number(document.documentElement.dataset.answers ?? 0));
    await app.UntilFor(limit, "two answers of the page to the host", (count: number) =>
        Number(document.documentElement.dataset.answers ?? 0) >= count + 2, before);
}