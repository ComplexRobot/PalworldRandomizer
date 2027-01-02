import { ReloadLimit } from "../../../../PalworldRandomizer.DomRenderer/Browser/ReloadLimit.ts";
import { ThreadPoolSize } from "../../../../PalworldRandomizer.DomRenderer/Browser/ThreadPoolSize.ts";
import { LateStartSeconds } from "../../../../PalworldRandomizer.DomRenderer/UI/DotNet/LateStartSeconds.ts";
import { StorageKey } from "../../../../PalworldRandomizer.DomRenderer/UI/Settings/PageStorage.ts";
import { SettingsName } from "../../../../PalworldRandomizer.DomRenderer/UI/Settings/SettingsName.ts";
import { BrowserNames } from "../../host-questions/BrowserName.ts";
import { Archive, Mappings } from "../driver/GameFolder.ts";
import type { ITestWorld } from "../driver/ITestWorld.ts";
import type { IVersionTest } from "../driver/IVersionTest.ts";
import type { Toast } from "../driver/Toast.ts";
import type { Visit } from "../driver/Visit.ts";
import { Words } from "../driver/Words.ts";
import { NoteGames } from "../page/NoteGames.ts";
import { NoteWorkers } from "../page/NoteWorkers.ts";
import { PageNames } from "../page/PageNames.ts";
import { SetupLayout } from "../page/SetupLayout.ts";
import { DotNetScript } from "./DotNetScript.ts";
import { Chromium } from "./Engines.ts";
import { ChangeIcons, SavedIcons, ShownIcons, StoredIcons, WholeIcon } from "./Icons.ts";
import { GameVersion, MadeUpError, MadeUpToast, MissingFiles, Ready, RefusedFiles, Status, Toasts } from "./Texts.ts";

/** The seconds that a page stays open in the test, in which nothing may go wrong. */
const _openSeconds = 600;

/** The controls of Setup at a first visit: the language, and a text box, a warning and two buttons for each file. */
const _setupControls = 9;

/** The last second before the app tells of a .NET that has not started. */
const _lastSecond = 1;

/** Requires that the page is isolated under the subpath, that .NET started after the splash and that nothing failed. */
async function CheckStart({ Visit: visit, Log: log }: ITestWorld): Promise<void> {
    await visit.Shows("the page is isolated by the service worker of the subpath", async () => ({
        IsIsolated: crossOriginIsolated,
        Scope: (await navigator.serviceWorker.getRegistration())?.scope,
    }), { IsIsolated: true, Scope: visit.Address });
    await visit.RunsDotNet("the first visit");
    await visit.Shows("files of .NET that loaded before the splash closed", () => performance
        .getEntriesByType("resource").filter(entry => entry.name.includes("/_framework/")
            && entry.startTime < (window.SplashClosed ?? Infinity)).map(entry => entry.name), []);
    await visit.Shows("the load messages of Emscripten that the app keeps from the workers of .NET", least => {
        const { Loads: loads, Kept: kept } = window.WorkerMessages;
        return [loads, kept.length >= least, kept.every(messages => messages.length === 1 && messages[0] === true)];
    }, [0, true, true], ThreadPoolSize);
    visit.Holds("an empty error log", await log.Text(), "");
}

/** Opens the list of the normal Pals from the New Tab page, and waits until their icons show this. */
async function CheckShownIcons(visit: Visit, step: string, expected: number | string): Promise<void> {
    const { Page: page } = visit;
    await page.getByRole("button", { name: Words("RandomizerSettingsPageName"), exact: true }).first().click();
    await page.getByRole("button", { name: Words("PossiblePalSpawnsCategoryName"), exact: true }).click();
    await page.locator(".group-button:visible").first().click();
    await visit.Shows(step, ShownIcons, [expected]);
}

/** Requires the data of the made-up game in the settings and in the database. */
async function CheckGame({ Visit: visit, Setup: setup, Toasts: toasts }: ITestWorld): Promise<void> {
    await setup.Says("Setup after the first choice of both files", Ready(GameVersion));
    await toasts.Came("the toasts after the first choice", [Toasts.Passed]);
    await visit.Shows("the saved version of the game", key => {
        const settings: unknown = JSON.parse(localStorage.getItem(key) ?? "{}");
        return typeof settings === "object" && settings !== null && "GameVersion" in settings
            ? settings.GameVersion : null;
    }, GameVersion, StorageKey(SettingsName));
    await visit.Shows("the pictures of the icons in the database", StoredIcons, SavedIcons);
    await visit.Shows("icons of characters that the database misses", saved =>
        window.ToldGames.at(-1)?.Lists.Characters.map(({ Icon: icon }) => icon)
            .filter(icon => icon === null || !saved.includes(icon)), [], SavedIcons.map(([name]) => name));
    await setup.PointsToNewTab("the highlight of the plus after the first loading", true);
    await setup.OpenNewTab();
    await setup.PointsToNewTab("the highlight of the plus after a click on it", false);
    await CheckShownIcons(visit, "the pictures in the list of the Pals", WholeIcon);
    await visit.Page.getByRole("tab").first().click();
}

/**
 * Comes back to the page as if it had reloaded itself up to its limit before. An isolated page forgets that, so that a
 * later loss of the isolation can lead to reloads again.
 */
async function ComeBack(visit: Visit): Promise<void> {
    await visit.Page.evaluate(reloads => {
        history.replaceState(reloads, "");
    }, ReloadLimit);
    await visit.Reload();
    await visit.Shows("the number of reloads that an isolated page remembers", () => history.state as unknown, null);
}

/** The next visit in Chromium, which remembers the files: they load alone, and no icon is written again. */
async function CheckRememberedFiles({ Visit: visit, Setup: setup, Toasts: toasts, Log: log }: ITestWorld):
Promise<void> {
    await visit.Page.evaluate(ChangeIcons);
    await ComeBack(visit);
    await visit.Shows("the New Tab page on the next visit", () =>
        document.querySelector(".page-buttons") !== null, true);
    await setup.Open();
    await setup.Says("Setup on the next visit", Ready(GameVersion));
    await toasts.Came("no toast for remembered files", []);
    await setup.PointsToNewTab("the highlight of the plus on the next visit", false);
    await visit.Shows("the icons that the next visit left as they were", StoredIcons,
        SavedIcons.map(([name]) => [name, PageNames.NoPicture]));
    await setup.OpenNewTab();
    await CheckShownIcons(visit, "the list of the Pals with damaged pictures", "none");
    await log.HasAtLeast("the damaged pictures", "The browser cannot draw the icon", 1);
}

/** A change of the archive and the next visit in Firefox and Safari, which remember no file. */
async function CheckForgottenFiles(world: ITestWorld): Promise<void> {
    const { Visit: visit, Setup: setup, Toasts: toasts, Files: files } = world;
    await setup.ShowsBoxes("both files chosen", [Archive, false, true], [Mappings, false, true]);
    await visit.Shows("the buttons for a dialog in each box", () => [...document.querySelectorAll("[data-game-file]")]
        .map(box => box.querySelectorAll(".framed-button").length), [1, 1]);
    files.Put("archive_later_version.pak", Archive);
    await setup.TestAgain();
    await setup.ShowsNote("the note at an archive that changed", Archive, Words("FileChangedText", Archive));
    await ComeBack(visit);
    await toasts.Show("the toasts on the next visit", MissingFiles);
    await setup.ShowsBoxes("the next visit", ["", true, false], ["", true, false]);
    await visit.RunsDotNet("the next visit");
    await visit.Shows("the icons on the next visit", StoredIcons, SavedIcons);
}

/**
 * Turns the page into that of a phone, closes the toasts, which cover the boxes there, and requires that a tap opens
 * the message of the warning beside the archive with every part of it on the screen.
 */
async function CheckWarningOnPhone({ Visit: visit, Setup: setup, Toasts: toasts }: ITestWorld,
    refused: Toast): Promise<void> {
    await visit.BecomePhone();
    await toasts.Close(MadeUpToast, [refused]);
    await toasts.Close(refused, []);
    await visit.Tap(setup.WarningOf(Archive));
    await visit.Shows("the message of the warning beside the archive on the screen of a phone", () => {
        const area = document.querySelector(".warning-message:popover-open")?.getBoundingClientRect();
        return area !== undefined && area.width > 0 && area.left >= 0 && area.top >= 0
            && area.right <= innerWidth && area.bottom <= innerHeight;
    }, true);
}

/**
 * The tests of a first visit and the next one. A test of the logic has no service worker, no isolated page and no .NET
 * that loads its files and threads, and no browser that keeps files, icons and settings from one visit to the next.
 */
export const FirstVisitTests: readonly IVersionTest[] = [{
    Name: "The app starts under a subpath, loads the game from the chosen files and goes on at the next visit",
    Engines: BrowserNames,
    Changes: [NoteWorkers, NoteGames],

    /** Starts the app, chooses both files, leaves the page open and comes back. */
    async Run(world) {
        const { Visit: visit, Clock: clock, Setup: setup, Toasts: toasts, Files: files } = world;
        await visit.Start();
        await toasts.Came("the toasts of a first visit", MissingFiles);
        await CheckStart(world);
        await setup.GiveBoth(files);
        await CheckGame(world);
        await clock.PassAnswered(_openSeconds);
        await toasts.Show("the toasts of a page that stayed open", []);
        await setup.Says("Setup on a page that stayed open", Ready(GameVersion));

        if (visit.RemembersFiles) {
            await CheckRememberedFiles(world);
        } else {
            await CheckForgottenFiles(world);
        }
    },
}, {
    Name: "The app works before .NET has loaded, tells of a late .NET and tests the waiting files then",
    Engines: Chromium,
    Faults: { Held: DotNetScript },

    /** Uses the app while the server holds back .NET. */
    async Run(world) {
        const { Visit: visit, Clock: clock, Setup: setup, Toasts: toasts, Log: log, Server: server,
            Files: files } = world;
        const refused = RefusedFiles(Status.GoneArchive);
        await visit.Start();
        await server.Asked();
        await visit.Page.setViewportSize({ width: 1000, height: 700 });
        await toasts.Came("the toasts of a first visit", MissingFiles);
        await visit.Detail("the controls of Setup beside the toasts in a small window", SetupLayout,
            { Count: _setupControls, Covered: [], Misplaced: [] });
        await setup.GiveBoth(files);
        await setup.Says("Setup while the server holds back .NET", Status.Waiting);
        await visit.MeetError(MadeUpError);
        await log.Has("an error before .NET has loaded", MadeUpError, 1);
        await clock.PassSeconds(LateStartSeconds - _lastSecond);
        await toasts.Show("the toasts before .NET is late", [MadeUpToast]);
        await clock.PassSeconds(_lastSecond);
        await toasts.Show("the toasts once .NET is late", [MadeUpToast, Toasts.Late]);
        files.Remove(Archive);
        server.Release();
        await setup.Says("Setup after the waiting archive went away", Status.GoneArchive);
        await setup.ShowsBoxes("the waiting archive went away", [Archive, true, false], [Mappings, false, false]);
        await log.Has("the archive that went away", "NotFoundError", 1);
        await toasts.Show("no toast of a late .NET once it runs", [MadeUpToast, refused]);
        await CheckWarningOnPhone(world, refused);
        files.Put("archive.pak", Archive);
        await setup.TestAgain();
        await setup.Says("Setup after another test", Ready(GameVersion));
    },
}];