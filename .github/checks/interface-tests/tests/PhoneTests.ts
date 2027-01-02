import { LiesInWindow } from "../page/Boxes.ts";
import { FingerFaults } from "../page/FingerFaults.ts";
import type { ITest } from "../page/ITest.ts";
import { WindowCuts } from "../page/LayoutFaults.ts";
import {
    Button, CloseOf, Count, Focus, Need, Page, PageButton, Plus, Shown, Strip, Tab, TextOf,
} from "../page/Looks.ts";
import { PreventsZoom } from "../page/PhoneZoom.ts";
import { ByFinger } from "../page/Press.ts";
import { OpenCategory } from "../page/SettingRows.ts";
import { OpenSetup, TypeBadFormat } from "../page/SetupPage.ts";
import type { TestApp } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";
import { See, Still } from "../page/Waiting.ts";

/** The number of text boxes and dropdowns into which a phone zooms. Fails when the page shows none of one kind. */
function ZoomingBoxes(): number {
    return ["textarea", "select"].flatMap(kind => {
        Need(kind, Page());
        return Shown(kind, Page()).filter(box => !PreventsZoom(box));
    }).length;
}

/** Fails when a finger cannot reach a control of the part. Small controls and cut texts are details. */
async function CheckScreen(app: TestApp, name: string, selector = "#app"): Promise<void> {
    await app.Step(`the controls of ${name}`, () => Still(() => Need(".window").scrollTop),
        [() => FingerFaults(selector), ""]);
    await app.Detail(`the controls and the texts of ${name}`, null,
        [() => FingerFaults(selector, true), ""], [WindowCuts, ""]);
}

/**
 * The tests of the app on a phone. A test of the logic has no layout, so it cannot show what a finger hits. Each hold
 * leaves other parts out of view.
 */
export const PhoneTests: readonly ITest[] = ([["upright", 360, 696], ["on its side", 800, 256]] as const)
    .map(([hold, width, height]): ITest => ({
        Name: `a finger reaches and uses each control on a phone that stands ${hold}`,
        HasTouch: true,
        World: { Size: [width, height] },
        Errors: 1,

        /** Uses the tabs, the search, the languages, the settings and a message by taps alone. */
        async Run(app) {
            await app.Step("a new tab", () => app.Tap(Plus), [Strip, "1 2*"]);
            await CheckScreen(app, "the New Tab page");
            await app.Step("the search", async () => {
                await app.Tap(() => Need(".search-box", Page()));
                await See(() => document.activeElement === Need(".search-box", Page()), true);
                await app.Put("generate");
            }, [() => Shown(".page-button", Page()).length, 1]);
            await CheckScreen(app, "the search");
            await app.Step("the page that it found", () => app.Tap(PageButton("RandomizerGenerate")),
                [() => TextOf(Tab(2)()), Words("RandomizerGeneratePageName")]);
            await CheckScreen(app, "a page with panels");
            await app.Step("the first tab", () => app.Tap(Tab(1)), [Strip, "1* 2"]);
            await app.Step("the languages", () => app.Tap(Button("LanguageButtonName")),
                [Count(".pop-up"), 1]);
            await CheckScreen(app, "the list", ".pop-up:popover-open");
            await app.Step("a language", () => app.Tap(() => Shown(".pop-up .pop-up-row")[1] ?? null),
                [Count(".pop-up"), 0], [Focus, Words("LanguageButtonName")]);
            await OpenSetup(app, ByFinger(app));
            await CheckScreen(app, "Setup");
            await app.Detail("no text box is so small that a phone zooms", null, [ZoomingBoxes, 0]);
            await TypeBadFormat(app, ByFinger(app));
            await app.Step("a tap on the warning", () => app.Tap(() => Shown(".dates .warning-button")[0] ?? null),
                [Count(".warning-message"), 1],
                [LiesInWindow(".warning-message"), true]);
            await app.Step("a tap beside it", () => app.Tap(() => Shown(".dates h2")[0] ?? null),
                [Count(".warning-message"), 0]);
            await app.Step("the licenses", () => OpenCategory(app, "Licenses", ByFinger(app)));
            await CheckScreen(app, "the licenses");
            await app.Step("the settings close", () => app.Tap(CloseOf(3)), [Strip, "1 2* x3"]);
            await app.Step("a message", () => {
                app.MeetError("A made-up error.");
            }, [Count(".toast"), 1]);
            await CheckScreen(app, "the message", ".toast");
            await app.Step("its X", () => app.Tap(Button("CloseToastButtonName")), [Count(".toast"), 0]);
        },
    }));