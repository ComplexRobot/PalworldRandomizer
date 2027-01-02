import { MaximumLogLength } from "../../../../PalworldRandomizer.DomRenderer/Browser/MaximumLogLength.ts";
import { ErrorLogKey } from "../../../../PalworldRandomizer.DomRenderer/Renderer/ErrorLogKey.ts";
import { GameFileNames } from "../../../../PalworldRandomizer.DomRenderer/UI/GameFiles/GameFileNames.ts";
import { StorageKey } from "../../../../PalworldRandomizer.DomRenderer/UI/Settings/PageStorage.ts";
import { SettingsName } from "../../../../PalworldRandomizer.DomRenderer/UI/Settings/SettingsName.ts";
import { BrowserNames } from "../../host-questions/BrowserName.ts";
import { Mappings } from "../driver/GameFolder.ts";
import type { IVersionTest } from "../driver/IVersionTest.ts";
import type { Visit } from "../driver/Visit.ts";
import { BlockDatabases } from "../page/BlockDatabases.ts";
import { PageNames } from "../page/PageNames.ts";
import { DotNetScript } from "./DotNetScript.ts";
import { Chromium } from "./Engines.ts";
import { StoredIcons } from "./Icons.ts";
import { GameVersion, MissingFiles, Ready, Toasts } from "./Texts.ts";

/** The key under which another page of the site fills the storage. */
const _otherKey = "test-other-page";

/** The languages that the user chooses one after the other. The code of the second one is longer. */
const _language = "es-ES";
const _longerLanguage = "es-419";

/** The names of the errors with which the browser refuses what finds no space, and a storage that it blocks. */
const _fullError = "QuotaExceededError";
const _blockedError = "SecurityError";

/** How often the app asks for a database for each game file: at the start and at its choice. */
const _requestsForFile = 2;

/** The length of the first text that FillStorage adds. It is more than Chromium keeps for a site. */
const _firstLength = 2 ** 23;

/** Fills the local storage up to its last character with a text under the key. */
async function FillStorage(visit: Visit, key: string): Promise<void> {
    await visit.Page.evaluate(([name, full, first]) => {
        let text = "";

        for (let size = first; size >= 1; size /= 2) {
            try {
                localStorage.setItem(name, text + "x".repeat(size));
                text += "x".repeat(size);
            } catch (error: unknown) {
                if (!(error instanceof DOMException) || error.name !== full) {
                    throw error;
                }
            }
        }
    }, [key, _fullError, _firstLength] as const);
}

/** Takes the text under the key out of the storage. */
async function EmptyStorage(visit: Visit, key: string): Promise<void> {
    await visit.Page.evaluate(name => {
        localStorage.removeItem(name);
    }, key);
}

/** Chooses the language with the code in the list of the languages, whose button already speaks another one. */
async function ChooseLanguage(visit: Visit, code: string): Promise<void> {
    await visit.Page.locator("#app button.flat-button:has(> img.flag)").click();
    await visit.Page.locator("[role=menu]:popover-open [role=menuitemradio]")
        .filter({ has: visit.Page.locator(`[lang="${code}"]`) }).click();
}

/** Waits until the saved settings hold the language. */
async function HasSaved(visit: Visit, step: string, code: string): Promise<void> {
    await visit.Shows(step, ([key, language]) => localStorage.getItem(key)?.includes(`"${language}"`), true,
        [StorageKey(SettingsName), code] as const);
}

/**
 * The tests of a storage that the browser blocks or that is full. The storage of a test of the logic is made up, so it
 * shows neither what a browser refuses nor with which error and at which character.
 */
export const StorageTests: readonly IVersionTest[] = [{
    Name: "The app starts with a full storage, makes room for new settings and errors, and logs what finds no space",
    Engines: Chromium,
    Faults: { Held: DotNetScript },

    /** Fills the storage with the error log, and then with the text of another page. */
    async Run({ Visit: visit, Log: log }) {
        const [first, refused, last] = ["The first error.", "The error that finds no space.", "The last error."];
        await visit.Start();
        await FillStorage(visit, ErrorLogKey);
        await visit.Reload();
        await visit.MeetError(first);
        await log.Has("an error with a full log", first, 1);
        await visit.Shows("the log cut to its newest part", ([key, longest]) =>
            (localStorage.getItem(key) ?? "").length <= longest, true, [ErrorLogKey, MaximumLogLength] as const);
        await ChooseLanguage(visit, _language);
        await HasSaved(visit, "the language in the saved settings", _language);

        // The log keeps its length with the next entry, so that one finds space where the longer setting finds none.
        await FillStorage(visit, _otherKey);
        await ChooseLanguage(visit, _longerLanguage);
        await log.Has("a setting that finds no space", _fullError, 1);
        await HasSaved(visit, "the saved settings after one that finds no space", _language);
        await EmptyStorage(visit, ErrorLogKey);
        await FillStorage(visit, _otherKey);
        await visit.MeetError(refused);
        await EmptyStorage(visit, _otherKey);
        await visit.MeetError(last);
        await log.Has("an error after the storage has space again", last, 1);
        await log.Has("the error that found no space", refused, 0);
    },
}, {
    Name: "The app runs without .NET, tells why and takes files when the browser blocks the storage",
    Engines: ["chromium", "firefox"],
    BlocksStorage: true,

    /** Opens the app in a browser that blocks the storage of every site. */
    async Run({ Visit: visit, Setup: setup, Toasts: toasts, Files: files }) {
        await visit.Start();
        await visit.Shows("the answer of a browser that blocks the storage", () => {
            try {
                return String(localStorage.length);
            } catch (error: unknown) {
                if (error instanceof DOMException) {
                    return error.name;
                }

                throw error;
            }
        }, _blockedError);
        await toasts.Came("the toasts with blocked storage", [Toasts.Blocked, ...MissingFiles]);
        const text = `${SettingsName} could not be read.`;
        visit.Holds(`"${text}" in the console: ${visit.Console.join("\n")}`,
            visit.Console.some(line => line.includes(text) && line.includes(_blockedError)), true);
        await setup.Give(files, Mappings);
        await setup.ShowsBoxes("a chosen file with blocked storage", ["", true, false], [Mappings, false, true]);
    },
}, {
    Name: "The game loads in a browser that blocks the databases, and the log tells of all icons in one entry",
    Engines: BrowserNames,
    Changes: [BlockDatabases],

    /** Chooses both files in a browser without a database. */
    async Run({ Visit: visit, Setup: setup, Log: log, Files: files }) {
        await visit.Start();
        await setup.GiveBoth(files);
        await setup.Says("Setup without a database", Ready(GameVersion));
        visit.Holds("a database that the browser refused",
            await visit.Page.evaluate(() => window.RefusedDatabases) > 0, true);
        await log.Has("one entry for each request for a file and one for the icons", PageNames.BlockedDatabase,
            _requestsForFile * GameFileNames.length + 1);
    },
}, {
    Name: "The game loads in a browser without space for its icons, and the log tells of all icons in one entry",
    Engines: Chromium,

    /** Takes the space from the site before its first write. */
    async Run({ Visit: visit, Setup: setup, Toasts: toasts, Log: log, Files: files }) {
        await visit.Start();
        await visit.Session.send("Storage.overrideQuotaForOrigin",
            { origin: new URL(visit.Address).origin, quotaSize: 1 });
        await setup.GiveBoth(files);
        await setup.Says("Setup without space for the icons", Ready(GameVersion));
        await visit.Shows("the icons in a full database", StoredIcons, []);
        await log.Has("one entry for each file and one for the icons", _fullError, GameFileNames.length + 1);
        await toasts.Came("the toasts without space", [...MissingFiles, Toasts.Passed]);
    },
}];