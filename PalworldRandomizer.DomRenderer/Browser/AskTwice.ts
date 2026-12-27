import { HasErrorName } from "../Renderer/HasErrorName.ts";

/**
 * Makes a request that the browser grants only after a click, and makes it once more when it fails with the error of
 * the name. Chromium learns of a click and of the request that it causes on separate ways. So it refuses a request that
 * overtakes its click, as after a press without a pause.
 */
export async function AskTwice<Answer>(ask: () => Promise<Answer>, refusal: string): Promise<Answer> {
    try {
        return await ask();
    } catch (error: unknown) {
        if (HasErrorName(error, refusal)) {
            return ask();
        }

        throw error;
    }
}