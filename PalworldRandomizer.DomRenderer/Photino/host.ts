import { ErrorText } from "../Renderer/ErrorText.ts";
import { OpenPage, PhotinoExternal, Post } from "./PhotinoExternal.ts";

/**
 * Tells the app that the page shows its splash, and then loads and starts the rest of the page, which is a script of
 * its own so that the splash does not wait for it. Hands the app each error of the start before it throws it again.
 */
async function Run(): Promise<void> {
    const external = PhotinoExternal();

    try {
        await OpenPage(external);
        await new Promise(resolve => {
            setTimeout(resolve, 80);
        });
        Post(external, "Shown");
        const page = await import("./AppPage.js");
        await page.StartAppPage(external);
    } catch (error: unknown) {
        Post(external, "Error", ErrorText(error));
        throw error;
    }
}

await Run();