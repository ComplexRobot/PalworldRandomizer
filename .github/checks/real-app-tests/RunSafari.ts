// Usage: node RunSafari.ts <publication of the browser version> <folder that mac_tools.sh filled> <Files or Page>
// Runs one group of the checks in the real Safari, and fails when one of them fails each time.
import Path from "node:path";
import { ReportPart } from "../test-report/ReportPart.ts";
import { MacDragSource } from "./mac/MacDragSource.ts";
import { AppServer } from "./safari/AppServer.ts";
import type { ISafariCheck } from "./safari/ISafariCheck.ts";
import { PageLink } from "./safari/PageLink.ts";
import { SafariBrowser } from "./safari/SafariBrowser.ts";
import { SafariFileChecks } from "./safari/SafariFileChecks.ts";
import { SafariPageChecks } from "./safari/SafariPageChecks.ts";
import { SafariRunner } from "./safari/SafariRunner.ts";
import { SafariStage } from "./safari/SafariStage.ts";

/** The checks of each group with the number of times that they load the app. */
const _groups: Readonly<Record<string, Readonly<{ Checks: readonly ISafariCheck[]; PageLimit: number }>>> = {
    Files: { Checks: SafariFileChecks, PageLimit: 3 },
    Page: { Checks: SafariPageChecks, PageLimit: 5 },
};

/** The left side, the top and the size of the window for the drags, which lies below that of Safari. */
const _sourcePlace = [4, 760, 60] as const;

/** Runs the group of the checks on the publication with the native tools. */
async function RunSafari(publication = "", tools = "", name = ""): Promise<void> {
    const group = _groups[name];

    if (group === undefined) {
        throw new Error(`No group of checks is called "${name}".`);
    }

    const link = new PageLink();
    await link.Open();
    const server = new AppServer(publication, link.Address);
    const source = new MacDragSource(Path.resolve(tools, "DragSource"), _sourcePlace);
    const start = performance.now();
    const browser = await SafariBrowser.Open(link, Path.resolve(tools, "SafariHelper"), await server.Serve());
    console.log(`Safari opened in ${String(Math.round(performance.now() - start))} ms`);
    const runner = new SafariRunner(() => new SafariStage({ Browser: browser, Link: link, Server: server,
        Source: source, MadeUpFiles: Path.resolve(tools, "files") }));

    try {
        const results = await runner.Run(group.Checks);
        ReportPart({ Part: `Safari, ${name}`, Checks: results, Starts: runner.PageCount, StartLimit: group.PageLimit,
            RepeatedInputs: runner.RepeatCount });
    } finally {
        browser.Close();
        source.Close();
        server.Close();
        link.Close();
    }
}

await RunSafari(...process.argv.slice(2));