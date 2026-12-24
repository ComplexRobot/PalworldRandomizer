import { emit, listen } from "@tauri-apps/api/event";

/** The event with which the host asks whether the page still runs. */
const _question = "PageAsked";

/** The event that answers the host. */
const _answer = "PageAnswered";

/**
 * Settles once the page is hidden. On Linux and macOS that of a minimized window is, and it draws no frame until the
 * user restores the window.
 */
export function PageHidden(): Promise<void> {
    return new Promise(resolve => {
        /** Settles the promise if the page is hidden. */
        function Look(): void {
            if (document.hidden) {
                resolve();
            }
        }

        document.addEventListener("visibilitychange", Look);
        Look();
    });
}

/**
 * Tells the host that the page shows, and from then on answers each of its questions whether the page still runs. The
 * host shows a message without an answer. Hands fail each error of an answer.
 */
export async function AnswerHost(fail: (error: unknown) => void): Promise<void> {
    await listen(_question, () => {
        emit(_answer).catch(fail);
    });
    await emit(_answer);
}