import type { Toast } from "./Toast.ts";
import type { Visit } from "./Visit.ts";

/** The toasts of the app. */
export class Messages {
    /** The page. */
    private readonly _visit: Visit;

    /** Takes the page. */
    public constructor(visit: Visit) {
        this._visit = visit;
    }

    /** Waits until exactly these toasts show. */
    public async Show(step: string, toasts: readonly Toast[]): Promise<void> {
        await this._visit.Shows(step, () => [...document.querySelectorAll(".toast")].map(
            (toast): readonly [string, string] => [toast.querySelector(".toast-title")?.textContent ?? "",
                toast.querySelector(".toast-text")?.textContent ?? ""]), toasts);
    }

    /** Requires that exactly these toasts came since the last look, also those that are gone, and forgets them. */
    public async Came(step: string, toasts: readonly Toast[]): Promise<void> {
        await this._visit.Shows(step, () => window.ToldTexts.Toasts, toasts);
        await this.Forget();
    }

    /** Requires that this toast came last since the last look, whatever came before it, and forgets them. */
    public async CameLast(step: string, toast: Toast): Promise<void> {
        await this._visit.Shows(step, () => window.ToldTexts.Toasts.at(-1), toast);
        await this.Forget();
    }

    /** Closes the toast with its button, and waits until exactly the others show. */
    public async Close([title]: Toast, others: readonly Toast[]): Promise<void> {
        await this._visit.Page.locator(".toast", { hasText: title }).locator(".close-toast").click();
        await this.Show(`the toasts after the user closed "${title}"`, others);
    }

    /** Forgets what the app told so far. */
    public async Forget(): Promise<void> {
        await this._visit.Page.evaluate(() => {
            window.ToldTexts = { Statuses: [], Toasts: [] };
        });
    }
}