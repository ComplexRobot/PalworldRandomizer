import { appendFileSync } from "node:fs";
import type { GameFolder } from "../driver/GameFolder.ts";
import type { IVersionTest } from "../driver/IVersionTest.ts";
import type { Visit } from "../driver/Visit.ts";
import { AddPicker } from "../page/AddPicker.ts";
import { ConnectCheck } from "../page/ConnectCheck.ts";
import { NoteWorkers } from "../page/NoteWorkers.ts";
import { PageNames } from "../page/PageNames.ts";
import { Chromium } from "./Engines.ts";
import { SavedIcons, StoredIcons } from "./Icons.ts";
import { GameVersion } from "./Texts.ts";

/** The names of the picked files: the pair that works, and copies to lose. */
const _archive = "archive.pak";
const _mappings = "mappings.usmap";
const _changed = "changed.pak";
const _gone = "gone.pak";
const _goneMappings = "gone.usmap";

/** How many loadings follow each other in the check of the memory. */
const _loadings = 20;

/** The milliseconds after which a page that stands still no longer feels usable. */
const _longestPause = 1000;

/** Has .NET load the files, whose archive can hold its bytes back, and gives the number of the request. */
async function Load(visit: Visit, archive: string, mappings: string, isHeld = false): Promise<number> {
    return visit.Page.evaluate(([first, second, holds]) => window.LoadCheck.Load(first, second, holds),
        [archive, mappings, isHeld] as const);
}

/** Requires exactly these states of the request since the last look, without the texts of errors and lists. */
async function Told(visit: Visit, step: string, request: number, states: readonly object[]): Promise<void> {
    await visit.Shows(step, () => window.LoadCheck.States.map(({ Error: error, Lists: lists, ...state }) =>
        ({ ...state, ...error === undefined ? {} : { Error: error !== "" },
            ...lists === undefined ? {} : { HasLists: true } })),
    states.map(state => ({ ...state, Request: request })));
    await visit.Page.evaluate(() => {
        window.LoadCheck.States = [];
    });
}

/** The states of files that pass and load. */
const _loaded: readonly object[] = [{ Kind: "Testing" }, { Kind: "Loading", GameVersion },
    { Kind: "Ready", GameVersion, HasLists: true }];

/** The states of files that the browser does not give any more. */
function Refused(archive: string, mappings: string, version: string | null): readonly object[] {
    return [{ Kind: "Testing" },
        { Kind: "Refused", Archive: archive, Mappings: mappings, GameVersion: version, Error: true }];
}

/** Files that change or go after the page has read them are no longer opened. */
async function CheckLostFiles(visit: Visit, files: GameFolder): Promise<void> {
    const unchanged = await Load(visit, _changed, _mappings);
    await Told(visit, "an archive before it changes", unchanged, _loaded);
    appendFileSync(files.PathOf(_changed), "later");
    const changed = await Load(visit, _changed, _mappings);
    await Told(visit, "an archive that changed", changed, Refused("Unopened", "NotTested", null));
    files.Remove(_gone);
    files.Remove(_goneMappings);
    const withoutArchive = await Load(visit, _gone, _mappings);
    await Told(visit, "an archive that is gone", withoutArchive, Refused("Unopened", "NotTested", null));
    const withoutMappings = await Load(visit, _archive, _goneMappings);
    await Told(visit, "a mapping file that is gone", withoutMappings, Refused("Passed", "Unopened", GameVersion));
}

/**
 * Waits until the held files got as many requests for bytes. An end of the request before that can meet issue #799, in
 * which .NET ends because it let go of the files while the request for their bytes was on its way.
 */
async function WaitForBytes(visit: Visit, count: number): Promise<void> {
    await visit.Shows("requests of .NET for bytes that the browser holds back", () =>
        window.LoadCheck.HeldReads, count);
}

/** A new request and Stop each end the one before, also while the browser holds its bytes back. */
async function CheckEndedRequests(visit: Visit): Promise<void> {
    const first = await Load(visit, _archive, _mappings, true);
    await Told(visit, "a request that waits", first, [{ Kind: "Testing" }]);
    await WaitForBytes(visit, 1);
    const second = await Load(visit, _archive, _mappings);
    await Told(visit, "a second request during the first", second, _loaded);
    const stopped = await Load(visit, _archive, _mappings, true);
    await Told(visit, "a request before its stop", stopped, [{ Kind: "Testing" }]);
    await WaitForBytes(visit, 2);
    await visit.Page.evaluate(async request => {
        await window.LoadCheck.Calls.Stop(request);
        window.LoadCheck.Release();
        await Promise.all(window.LoadCheck.Loads);
    }, stopped);
    await Told(visit, "no state after the stop", stopped, []);
}

/** Notes from now on how long the page stands still. Runs in the page. */
function WatchPauses(): void {
    let last = performance.now();
    setInterval(() => {
        const now = performance.now();
        window.LoadCheck.LongestPause = Math.max(window.LoadCheck.LongestPause, now - last);
        last = now;
    });
}

/** .NET loads the same files many times, the page stays usable meanwhile, and .NET holds none of them afterwards. */
async function CheckMemory(visit: Visit): Promise<void> {
    await visit.Page.evaluate(WatchPauses);

    for (let loading = 1; loading <= _loadings; loading++) {
        const request = await Load(visit, _archive, _mappings);
        await Told(visit, `loading ${String(loading)} of ${String(_loadings)}`, request, _loaded);
    }

    const pause = await visit.Page.evaluate(() => window.LoadCheck.LongestPause);
    visit.Holds(`a page that never stood still for a second during the loadings, but for ${pause.toFixed()} ms`,
        pause > 0 && pause < _longestPause, true);
    await visit.Page.evaluate(async () => {
        await Promise.all(window.LoadCheck.Loads);
    });
    await visit.Session.send("HeapProfiler.collectGarbage");
    await visit.Shows("requests that still hold their files", () =>
        window.LoadCheck.Handed.filter(files => files.deref() !== undefined).length, 0);
}

/** The app opens the database again after the browser has ended the connection. */
async function CheckLostConnection(visit: Visit): Promise<void> {
    await visit.Page.evaluate(async () => {
        const opening = indexedDB.open(window.PageNames.IconDatabase);
        await new Promise(resolve => {
            opening.onsuccess = resolve;
        });
        opening.result.onclose = () => {
            document.documentElement.dataset.connectionEnded = "";
        };
    });
    await visit.Session.send("Storage.clearDataForOrigin",
        { origin: new URL(visit.Address).origin, storageTypes: "indexeddb" });
    await visit.Shows("a connection that the browser ended", () =>
        document.documentElement.dataset.connectionEnded, "");
    const request = await Load(visit, _archive, _mappings);
    await Told(visit, "a loading after a lost connection", request, _loaded);
    await visit.Shows("the icons after a lost connection", StoredIcons, SavedIcons);
}

/**
 * The tests of the calls of .NET that Setup cannot show. A test of the logic has no .NET whose threads start, whose
 * requests end while the browser reads their bytes, and which can keep a hold on the files.
 */
export const CallTests: readonly IVersionTest[] = [{
    Name: ".NET starts only with every assembly, gives up lost files and ended requests and leaks no file",
    Engines: Chromium,
    Faults: { HoldsLastAssembly: true },
    Changes: [NoteWorkers],

    /** Calls .NET in the place of Setup. */
    async Run({ Visit: visit, Server: server, Files: files }) {
        await visit.Start();
        await server.Asked();
        await visit.BecomesIdle();
        await visit.Shows("threads of .NET before its last assembly", () => window.WorkerMessages.Threads, 0);
        server.Release();
        await visit.RunsDotNet("the last assembly");
        await visit.Shows("threads of .NET after its last assembly", () => window.WorkerMessages.Threads > 0, true);
        const names = [_archive, _mappings, _changed, _gone, _goneMappings];
        const sources = [_archive, _mappings, _archive, _archive, _mappings];
        const paths = names.map((name, place) => files.Put(sources[place] ?? name, name));
        await visit.Page.evaluate(AddPicker);
        await visit.Page.locator(`#${PageNames.Picker}`).setInputFiles(paths);
        await visit.Page.evaluate(ConnectCheck);
        await CheckLostFiles(visit, files);
        await CheckEndedRequests(visit);
        await CheckMemory(visit);
        await CheckLostConnection(visit);
    },
}];