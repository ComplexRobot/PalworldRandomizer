import { StorageKey } from "../../../../PalworldRandomizer.DomRenderer/UI/Settings/PageStorage.ts";
import { SettingsName } from "../../../../PalworldRandomizer.DomRenderer/UI/Settings/SettingsName.ts";
import { Archive, Mappings } from "../driver/GameFolder.ts";
import type { ITestWorld } from "../driver/ITestWorld.ts";
import type { IVersionTest } from "../driver/IVersionTest.ts";
import { LargeAreas, LargeCharacters } from "../driver/LargeGame.ts";
import { StepFailure } from "../driver/StepFailure.ts";
import type { Toast } from "../driver/Toast.ts";
import type { Visit } from "../driver/Visit.ts";
import { HoldIcons } from "../page/HoldIcons.ts";
import { NoteGames } from "../page/NoteGames.ts";
import { Chromium } from "./Engines.ts";
import { GameVersion, LaterVersion, MissingFile, NewVersion, Ready, RefusedFiles, Status, Toasts } from "./Texts.ts";

/** The seconds of a long loading, which are more than the page waits for an answer of .NET. */
const _longSeconds = 75;

/** A file with a fault or of another version that the user drops, and what the app then says. */
interface IDroppedFile {
    /** The name of the made-up file. */
    readonly File: string;

    /** The box on which the user drops it. */
    readonly Box: string;

    /** What Setup says at the end. */
    readonly Status: string;

    /** The toasts, in their order. */
    readonly Toasts: readonly Toast[];

    /** The text of the one new entry in the error log, if any. */
    readonly Logged?: string;

    /** Whether the plus points to a new tab. */
    readonly IsPlusNext: boolean;
}

/** The text of the error with which .NET refuses files. */
function Refusal(archive: string, mappings: string): string {
    return `The archive is ${archive} and the mapping file is ${mappings}.`;
}

/** The files that the user drops one after the other on an app that has loaded the good pair. */
const _drops: readonly IDroppedFile[] = [{
    File: "archive_cut_short.pak",
    Box: Archive,
    Status: Status.BrokenArchive,
    Toasts: [RefusedFiles(Status.BrokenArchive)],
    Logged: Refusal("Unreadable", "NotTested"),
    IsPlusNext: false,
}, {
    File: "archive_without_cages.pak",
    Box: Archive,
    Status: Status.LoadingFailed,
    Toasts: [Toasts.LoadingFailed],
    Logged: "CapturedCage",
    IsPlusNext: false,
}, {
    File: "archive_later_version.pak",
    Box: Archive,
    Status: Ready(LaterVersion),
    Toasts: [Toasts.Passed, NewVersion(LaterVersion, true)],
    IsPlusNext: true,
}, {
    File: "archive_broken_icons.pak",
    Box: Archive,
    Status: Ready(GameVersion),
    Toasts: [Toasts.Passed, NewVersion(GameVersion, true)],
    Logged: "Characters concerned: ",
    IsPlusNext: true,
}, {
    File: "archive_broken_lists.pak",
    Box: Archive,
    Status: Ready(GameVersion),
    Toasts: [Toasts.Passed],
    Logged: "Words, symbols or columns for the lists are missing in the game files or cannot be read.",
    IsPlusNext: true,
}, {
    File: "mappings_damaged.usmap",
    Box: Mappings,
    Status: Status.BrokenMappings,
    Toasts: [RefusedFiles(Status.BrokenMappings)],
    Logged: Refusal("Passed", "Unreadable"),
    IsPlusNext: false,
}, {
    File: "mappings_old.usmap",
    Box: Mappings,
    Status: Status.OldMappings,
    Toasts: [Toasts.OldMappings],
    Logged: Refusal("Passed", "OutOfDate"),
    IsPlusNext: false,
}];

/** Drops the file and requires what the app says of it. */
async function CheckDrop({ Setup: setup, Messages: messages, Log: log, Files: files }: ITestWorld,
    drop: IDroppedFile): Promise<void> {
    await setup.Drop(drop.Box, files.Put(drop.File, drop.Box));
    const step = `the toasts after ${drop.File}`;

    if (drop.Status === Status.LoadingFailed) {
        // The toast that both files passed can go before it shows.
        await messages.CameLast(step, Toasts.LoadingFailed);
    } else {
        await messages.Came(step, drop.Toasts);
    }

    await setup.Says(`Setup after ${drop.File}`, drop.Status);
    await setup.PointsToNewTab(`the highlight of the plus after ${drop.File}`, drop.IsPlusNext);

    if (drop.Logged !== undefined) {
        await log.Has(drop.File, drop.Logged, 1);
    }
}

/**
 * The milliseconds for which the page may stand still when the lists of the large game arrive, and how often the test
 * loads the game until one loading stays below, because the machine can be busy with other work.
 */
const _longestPause = 50;
const _largeLoadings = 3;

/** Waits for the lists of the large game from as many loadings, and gives how long the page stood still at the last. */
async function PauseOfLargeGame(visit: Visit, loadings: number): Promise<number> {
    await visit.Shows(`the lists of large game ${String(loadings)}`, () => {
        const games = window.ToldGames.filter(game => game.Pause !== null).slice(1);
        return [games.length, games.at(-1)?.Lists.Areas.length ?? 0, games.at(-1)?.Lists.Characters.length ?? 0];
    }, [loadings, LargeAreas, LargeCharacters]);
    return visit.Page.evaluate(() => window.ToldGames.at(-1)?.Pause ?? Infinity);
}

/** Loads a game as large as the real one. That its lists leave the page free is a detail. */
async function CheckLargeGame({ Visit: visit, Setup: setup, Files: files }: ITestWorld): Promise<void> {
    await setup.Drop(Archive, files.Put("archive_large.pak", Archive));
    const pauses = [await PauseOfLargeGame(visit, 1)];
    const step = "the milliseconds for which the page stands still at the lists of a large game";
    await visit.Details.Look(step, null, async () => {
        while (!pauses.some(pause => pause < _longestPause)) {
            if (pauses.length === _largeLoadings) {
                throw new StepFailure(step, `one loading below ${String(_longestPause)}`, pauses.map(Math.round));
            }

            await setup.TestAgain();
            pauses.push(await PauseOfLargeGame(visit, pauses.length + 1));
        }
    });
}

/**
 * The tests of the test and the loading of the game files by .NET. A test of the logic has a made-up .NET, which reads
 * no file, sends no large lists over its threads and answers no question of the page during a loading.
 */
export const GameDataTests: readonly IVersionTest[] = [{
    Name: "Setup and the toasts tell what is wrong with each kind of damaged, old or later game file",
    Engines: Chromium,
    Changes: [NoteGames],

    /** Drops one file after the other. */
    async Run(world) {
        const { Visit: visit, Setup: setup, Messages: messages, Files: files } = world;
        await visit.Start();
        await setup.GiveBoth(files);
        await setup.Says("Setup before the files with a fault", Ready(GameVersion));
        await CheckLargeGame(world);
        await setup.Says("Setup after the large game", Ready(GameVersion));
        await messages.Forget();

        for (const drop of _drops) {
            await CheckDrop(world, drop);
        }

        // The mapping file stays the old one, which does not fit the archive of an updated game either.
        files.Put("archive_updated.pak", Archive);
        await visit.Reload();
        await setup.Open();
        await setup.Says("Setup after an update of the game", Status.OldMappings);
        await messages.Came("the toasts after an update of the game",
            [Toasts.OldMappings, NewVersion(LaterVersion, false)]);
    },
}, {
    Name: "A long loading goes on as long as .NET answers, and a newer choice during it is the only one that counts",
    Engines: Chromium,
    Changes: [HoldIcons],

    /** Holds the loading, lets more than a minute pass and then chooses an archive of a later version. */
    async Run({ Visit: visit, Clock: clock, Setup: setup, Messages: messages, Files: files }) {
        await visit.Start();
        await messages.Came("the toasts of a first visit", [MissingFile(Archive), MissingFile(Mappings)]);
        await setup.GiveBoth(files);
        await visit.Shows("a loading that waits for the database", () => window.IconGate.IsHeld, true);
        await setup.Says("Setup at the start of the loading", Status.Loading);
        await clock.PassAnswered(_longSeconds);
        await setup.Says("Setup after more than a minute of the loading", Status.Loading);
        await setup.PointsToNewTab("the highlight of the plus during the loading", true);
        await messages.Came("the toasts of the loading", [Toasts.Passed]);
        await setup.Drop(Archive, files.Put("archive_later_version.pak", `later/${Archive}`));
        await setup.Says("Setup while the newest files wait", Status.Testing);
        await visit.Page.evaluate(() => {
            window.IconGate.Open();
        });
        await setup.Says("Setup after the newest files", Ready(LaterVersion));
        await visit.Shows("no result for the files before", text => window.ToldTexts.Statuses.includes(text), false,
            Ready(GameVersion));
        await messages.Came("the toasts for the newest files", [Toasts.Passed]);
        await visit.Shows("the saved version of the newest files", ([key, version]) =>
            localStorage.getItem(key)?.includes(version), true, [StorageKey(SettingsName), LaterVersion] as const);
    },
}];