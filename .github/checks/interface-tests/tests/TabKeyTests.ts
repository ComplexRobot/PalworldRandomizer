import type { ITest } from "../page/ITest.ts";
import { Focus, HasRing, Strip, Tab } from "../page/Looks.ts";
import { OpenTabs } from "../page/OpenTabs.ts";
import type { TestApp } from "../page/TestApp.ts";
import { Stays } from "../page/Waiting.ts";

/** Whether the engine is that of Firefox, whose browser on a Mac keeps two shortcuts for itself. */
function IsFirefox(): boolean {
    return navigator.userAgent.includes("Firefox/");
}

/** Goes through the tabs by the brackets of a Mac. */
async function PressBrackets(app: TestApp): Promise<void> {
    await app.Press("Shift+Meta+BracketLeft");

    if (IsFirefox()) {
        await Stays(Strip, "1 2 3* x4");
        return;
    }

    await app.Step("a bracket goes back", null, [Strip, "1 2* 3 x4"]);
    await app.Step("the other one goes on", () => app.Press("Shift+Meta+BracketRight"), [Strip, "1 2 3* x4"]);
}

/**
 * The tests of the tab strip with the keyboard. A test of the logic gets its keys from a script, so it cannot show
 * which shortcuts a browser keeps for itself, and where the Tab key goes.
 */
export const TabKeyTests: readonly ITest[] = [
    // Each system has shortcuts of its own.
    ...(["Windows", "Mac"] as const).map((system): ITest => ({
        Name: `the shortcuts of the tabs work as on ${system}`,
        World: { System: system },

        /** Adds, closes, brings back and selects tabs by their shortcuts. */
        async Run(app) {
            const main = system === "Mac" ? "Meta" : "Control";
            await app.Step("a new tab", () => app.Press(`${main}+KeyT ${main}+KeyT`), [Strip, "1 2 3*"]);
            await app.Step("a held shortcut opens one", () => app.Press(`${main}+KeyTx4`), [Strip, "1 2 3 4*"]);
            await app.Step("a held shortcut closes one", () => app.Press(`${main}+KeyWx3`), [Strip, "1 2 3* x4"]);
            await app.Step("the first digit", () => app.Press(`${main}+Digit1`), [Strip, "1* 2 3 x4"]);
            await app.Step("a held Ctrl+Tab goes on and on", () => app.Press("Control+Tabx2"), [Strip, "1 2 3* x4"]);
            await app.Step("Ctrl+Tab goes round the end", () => app.Press("Control+Tab"), [Strip, "1* 2 3 x4"]);
            await app.Step("Ctrl+Shift+Tab goes back", () => app.Press("Control+Shift+Tab"), [Strip, "1 2 3* x4"]);

            if (system === "Mac") {
                await PressBrackets(app);
            }

            await app.Step("the closed tab comes back", () =>
                app.Press(system === "Mac" ? "Shift+Meta+KeyT" : "Control+Shift+KeyT"), [Strip, "1 2 3 4*"]);
        },
    })),
    {
        Name: "the keyboard alone reaches and uses each control of the strip",

        /** Walks through the strip with the Tab key and the arrows. */
        async Run(app) {
            const back = "Shift+Tab";
            await app.Step("back over the settings and the language to the plus", () =>
                app.Press(`${back} ${back} ${back}`), [Focus, "new-tab"], [HasRing, true]);
            await app.Step("the X of the selected tab", () => app.Press(back), [Focus, "close-tab-1"]);
            await app.Step("the tab", () => app.Press(back), [Focus, "tab-1"], [HasRing, true]);
            await app.Step("the plus by Enter", () => app.Press("Tab Tab Enter"), [Strip, "1 2*"]);
            await app.Step("the first tab by an arrow", async () => {
                await app.Press(`${back} ${back} ${back} ${back} ${back} ArrowLeft`);
            }, [Focus, "tab-1"], [Strip, "1 2*"]);
            await app.Step("Enter selects it", () => app.Press("Enter"), [Strip, "1* 2"], [Focus, "tab-1"]);
            await app.Step("Delete closes it", () => app.Press("Delete"), [Strip, "x1 2*"], [Focus, "tab-2"],
                [HasRing, true]);
            await app.Step("Undo by Enter gives the tab the focus", () => app.Press(`${back} Enter`), [Strip, "1* 2"],
                [Focus, "tab-1"]);
        },
    },
    {
        Name: "the arrows, Home and End go through the tabs, and a held Delete closes one",

        /** Moves the focus and the tab with it. */
        async Run(app) {
            await app.Step("three tabs", () => OpenTabs(app, 2), [Strip, "1 2 3*"]);
            await app.Step("Left", async () => {
                Tab(3)()?.focus();
                await app.Press("ArrowLeft");
            }, [Focus, "tab-2"]);
            await app.Step("Home and Left go round", () => app.Press("Home ArrowLeft"), [Focus, "tab-3"]);
            await app.Step("Right goes round", () => app.Press("ArrowRight"), [Focus, "tab-1"]);
            await app.Step("End", () => app.Press("End"), [Focus, "tab-3"]);
            await app.Step("a shortcut moves the tab to the left", () => app.Press("Control+ArrowLeft"),
                [Strip, "1 3* 2"], [Focus, "tab-3"], [HasRing, true]);
            await app.Step("and to the right", () => app.Press("Control+ArrowRight"), [Strip, "1 2 3*"]);
            await app.Step("a held Delete", () => app.Press("Deletex3"), [Strip, "1 2* x3"], [Focus, "tab-2"]);
        },
    },
];