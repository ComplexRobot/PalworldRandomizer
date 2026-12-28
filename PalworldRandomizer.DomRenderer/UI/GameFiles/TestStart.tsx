import Assert from "node:assert/strict";
import { act, render } from "@testing-library/react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { GameDataState } from "../Host/GameDataState.js";
import type { IGameFiles } from "../Host/IGameFiles.js";
import { TestGameData, TestGameFiles, TestHost } from "../Host/TestHost.ts";
import { NoIcons } from "../Icons/TestIconFiles.ts";
import type { LanguageTexts } from "../Languages/LanguageTexts.ts";
import { NewLicenses } from "../Licenses/TestLicenses.ts";
import { LocalizedApp } from "../LocalizedApp.tsx";
import { NewRandomizer } from "../Randomizer/TestRandomizerStore.ts";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import { LanguagesOf, NewSettings } from "../Settings/TestSettings.ts";
import { TabCommands } from "../Tabs/TabCommands.ts";
import type { Texts } from "../Texts/Texts.ts";
import { ToastCommands } from "../Toasts/ToastCommands.ts";
import { StartGameFiles } from "./StartGameFiles.ts";
import { Settle } from "./TestSettle.ts";

/** The texts of the UI, in English alone. */
const _languageTexts: LanguageTexts = Object.fromEntries<Texts>([["en", EnglishTexts]]);

/** What a test plans for the start of the app. */
interface IPlannedStart {
    /** What the choice of the game files does in the place of the members of TestGameFiles. */
    readonly Files?: Partial<IGameFiles>;

    /** The version of the game that the app loaded last. The app never loaded one without it. */
    readonly GameVersion?: string;

    /** Whether the host lacks the test of the files. */
    readonly LacksGameData?: true;
}

/** The started app and its stand-in host. */
interface IStartedApp {
    /** The choice of the game files. */
    readonly Files: ReturnType<typeof TestGameFiles>;

    /** The requests for a test of the files, in their order. */
    readonly Requests: ReturnType<typeof TestGameData>["Requests"];

    /** The errors that the app logged or showed. */
    readonly Errors: readonly unknown[];

    /** The tabs of the window. */
    readonly Tabs: TabCommands;

    /** The settings. */
    readonly Settings: ISettingsCommands;

    /** Has the newest request tell the UI the state. */
    readonly Tell: (state: GameDataState) => void;
}

/** Starts the whole UI in English on a host with game files, and shows the page to the user. */
export async function StartApp(plan: IPlannedStart = {}): Promise<IStartedApp> {
    const gameFiles = TestGameFiles(plan.Files);
    const gameData = TestGameData();
    const host = TestHost({ GameFiles: gameFiles, GameData: plan.LacksGameData === true ? null : gameData });
    const errors: unknown[] = [];
    const tabs = new TabCommands();
    const toasts = new ToastCommands();
    const settings = NewSettings("en", plan.GameVersion);
    const files = StartGameFiles(host, settings, tabs, toasts,
        { Log: error => errors.push(error), Show: error => errors.push(error) });
    Assert.ok(files);
    render(<LocalizedApp Host={host} Tabs={tabs} Licenses={NewLicenses()} GameFiles={files} Toasts={toasts}
        Settings={settings} Randomizer={NewRandomizer()} Languages={LanguagesOf("en", "de")}
        Icons={NoIcons()} LanguageTexts={_languageTexts} />);
    await Settle();
    act(() => {
        files.ShowPage();
    });
    return {
        Files: gameFiles,
        Requests: gameData.Requests,
        Errors: errors,
        Tabs: tabs,
        Settings: settings,

        /** Has the newest request tell the UI the state. */
        Tell(state) {
            const request = gameData.Requests.at(-1);
            Assert.ok(request);
            act(() => {
                request.Tell(state);
            });
        },
    };
}