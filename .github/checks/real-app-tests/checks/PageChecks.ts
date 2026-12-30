// The content policy of the released app is in force only in its own web view. The page of a test has another one, so a
// test of the logic cannot show what the policy blocks.
import Assert from "node:assert/strict";
import type { ICheck } from "../driver/ICheck.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { LoadedStatus, OpenSetup, WaitForStatus } from "./PageSteps.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The checks of the page as the app itself serves it. */
export const PageChecks: readonly ICheck[] = [
    {
        Name: "The page shows each category of its settings, and its content policy blocks a foreign picture alone",
        Kind: "Input",

        /** Opens all that shows a picture, a font or a text from a file. Only the real app has this policy. */
        async Run(stage) {
            const app = await stage.NewPage();
            await OpenSetup(app);
            await WaitForStatus(app, LoadedStatus);
            const count = await app.Page(() => probe.All(".category").length);

            for (const place of Array(count).keys()) {
                await app.ClickAt(await app.SpotAt(".category", place));
                await app.Until("the category", (wanted: number) =>
                    probe.All(".category")[wanted]?.getAttribute("aria-current") === "true", place);
            }

            await app.Click("details.licenses summary");
            await app.Until("the licenses", () => probe.All("textarea.licenses-text, .licenses-text").length > 0);
            Assert.deepEqual(await app.Page(() => probe.Blocked), [], "what the policy blocked of the app");
            await app.System.EvaluateInApp(
                "new Image().src = 'data:image/gif;base64,R0lGODlhAQABAAAAACw='; return '';");
            await app.Until("the blocked picture", () => probe.Blocked.join() === "img-src data");
        },
    },
];