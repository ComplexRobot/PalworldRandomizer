import { ReloadLimit } from "../../../../PalworldRandomizer.DomRenderer/Browser/ReloadLimit.ts";
import type { ITestWorld } from "../driver/ITestWorld.ts";
import type { IVersionTest } from "../driver/IVersionTest.ts";
import { Chromium } from "./Engines.ts";
import { MadeUpError, MissingFiles, Status, Toasts } from "./Texts.ts";

/** Requires that the page runs without isolation, for the reason in the console and in the error log. */
async function CheckReason({ Visit: visit, Log: log }: ITestWorld, reason: string): Promise<void> {
    await visit.Shows("a page without isolation", () => crossOriginIsolated, false);
    visit.Holds(`a warning in the console with "${reason}": ${visit.Console.join("\n")}`,
        visit.Console.some(text => text.includes(reason)), true);
    await log.Has("the reason", reason, 1);
}

/**
 * The tests of the service worker, which makes the page cross-origin isolated for .NET. A test of the logic has no
 * service worker, no reload that keeps the history or skips the cache, and no page that is isolated or not.
 */
export const IsolationTests: readonly IVersionTest[] = [{
    Name: "The app starts again after each reload by the user, also after more hard ones than its own limit",
    Engines: Chromium,
    Faults: { Held: /^IsolationWorker\.js$/ },
    KeepsLeftPages: true,

    /**
     * Reloads the page once in the ordinary way and then without the cache and the service worker. Chrome keeps only a
     * page that finished loading, and can show it again after a hard reload, so the service worker comes after that.
     */
    async Run({ Visit: visit, Server: server }) {
        await visit.Page.goto(visit.Address);
        await server.Asked();
        server.Release();
        await visit.WaitForApp("open the app with a late service worker");

        for (let reloads = 1; reloads <= ReloadLimit + 2; reloads++) {
            await visit.Reload(reloads > 1);
            visit.Holds(`isolated documents after ${String(reloads)} reloads, the last one among them`,
                [visit.Loads.filter(Boolean).length, visit.Loads.at(-1)], [reloads + 1, true]);
        }

        await visit.RunsDotNet("the last hard reload");
    },
}, {
    Name: "The app stops its reloads and runs without .NET when the service worker isolates no page",
    Engines: Chromium,
    Faults: { IdleWorker: true },

    /** Opens the app, which reloads itself up to its limit. */
    async Run(world) {
        const { Visit: visit, Toasts: toasts } = world;
        await visit.Start();
        await toasts.Came("the toasts at the limit of the reloads", [Toasts.NotIsolated, ...MissingFiles]);
        await CheckReason(world,
            `The page reloaded ${String(ReloadLimit)} times and is still not cross-origin isolated.`);
        // One load and three reloads, written out because a wrong limit of the app would pass otherwise.
        visit.Holds("whether each load was isolated", visit.Loads, [false, false, false, false]);
    },
}, {
    Name: "The app runs without .NET and tells of it when the script of the service worker is missing",
    Engines: Chromium,
    Faults: { Refused: /^IsolationWorker\.js$/ },

    /** Opens the app, chooses files and meets an error. */
    async Run(world) {
        const { Visit: visit, Setup: setup, Toasts: toasts, Log: log, Files: files } = world;
        await visit.Start();
        await setup.GiveBoth(files);
        await setup.Says("Setup without a service worker", Status.Stopped);
        await toasts.Show("the toasts without a service worker", [Toasts.FailedWorker]);
        await CheckReason(world, "(404)");
        await visit.MeetError(MadeUpError);
        await log.Has("an error without .NET", MadeUpError, 1);
    },
}];