import { emit, listen } from "@tauri-apps/api/event";

/** The event with which the host asks whether the page still runs. */
const _question = "PageAsked";

/** The event that answers the host. */
const _answer = "PageAnswered";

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