// Usage: node StartBrowser.ts <chromium, firefox or webkit>
// Starts the engine once as the tests do, draws a text and ends the browser, which shows that the installation works.
// The first start on a machine also takes up to four seconds longer than the next ones. Fails when the browser does not
// start.
import { BrowserNames } from "../host-questions/BrowserName.ts";
import { LoadPackage } from "../host-questions/LoadPackage.ts";
import { ShapeOf } from "./driver/ShapeOf.ts";

/** Starts and ends the browser that the argument names. */
async function StartBrowser(): Promise<void> {
    const engine = BrowserNames.find(name => name === process.argv[2]);

    if (engine === undefined) {
        throw new Error("Usage: node StartBrowser.ts <chromium, firefox or webkit>");
    }

    const browser = await LoadPackage("playwright-core")[engine].launch(ShapeOf(engine).Options);
    const page = await browser.newPage();
    await page.setContent("<p>A text</p>");
    await page.screenshot();
    await browser.close();
}

await StartBrowser();