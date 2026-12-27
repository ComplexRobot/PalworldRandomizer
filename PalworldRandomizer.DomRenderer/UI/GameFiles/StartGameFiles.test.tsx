import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { GameFileObstacle } from "../Host/GameFileObstacle.js";
import type { IGameFile } from "../Host/IGameFile.js";
import type { IGameFiles } from "../Host/IGameFiles.js";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { TabTitles } from "../Tabs/TestStrip.ts";
import { CloseToast, ToastText, ToastTitles } from "../Toasts/TestToasts.ts";
import {
    AllowButtonName, Marked, ShowSetup, Status, TextBox, TypeBothPaths, TypePath, Warning,
} from "./TestBoxes.ts";
import { Settle } from "./TestSettle.ts";
import { StartApp } from "./TestStart.tsx";

/** The milliseconds after which each toast that closes by itself is gone. */
const _longestToast = 60_000;

/** A host that kept both files, and whose look at a file ends as given. */
function WithKeptFiles(check: (file: IGameFile) => Promise<GameFileObstacle | null>): Partial<IGameFiles> {
    return { ReadKept: name => Promise.resolve({ Text: `Kept.${name}` }), Check: check };
}

AddLayout();
AddPopovers();
afterEach(cleanup);

await test("a first start shows Setup, and each file has a toast and a glow until its box holds one", async () => {
    const { Errors: errors } = await StartApp();
    Assert.deepEqual(TabTitles(), ["Settings*"]);
    Assert.deepEqual(ToastTitles(), ["Pal-Windows.pak is missing", "Mappings.usmap is missing"]);
    Assert.deepEqual(Marked("data-needed"), ["Archive", "Mappings"]);
    await TypePath("Archive", "/a.pak");
    Assert.deepEqual(ToastTitles(), ["Mappings.usmap is missing"]);
    Assert.deepEqual(Marked("data-needed"), ["Mappings"]);
    await TypePath("Mappings", "/m.usmap");
    Assert.deepEqual(ToastTitles(), []);
    Assert.deepEqual(Marked("data-needed"), []);
    Assert.deepEqual(errors, []);
});

await test("the user can close the toast of a missing file, whose box glows until it holds a good one", async () => {
    await StartApp({
        Files: { Check: file => Promise.resolve(file.Text === "/a.pak" ? null : "Missing") },
    });
    await CloseToast("Pal-Windows.pak is missing");
    await TypePath("Archive", "/wrong.pak");
    Assert.deepEqual(ToastTitles(), ["Mappings.usmap is missing"]);
    Assert.deepEqual(Marked("data-needed"), ["Archive", "Mappings"]);
    await TypePath("Archive", "/a.pak");
    Assert.deepEqual(Marked("data-needed"), ["Mappings"]);
});

await test("a start shows Setup for each kept file that the app cannot open, with a text for each reason", async () => {
    const reasons: readonly GameFileObstacle[] = ["Missing", "Folder", "Unopened", "Changed"];
    const told = new Set<string | null>();

    for (const reason of reasons) {
        const { Errors: errors } = await StartApp({
            Files: WithKeptFiles(file => Promise.resolve(file.Text === "Kept.Archive" ? reason : null)),
        });
        Assert.deepEqual([...TabTitles(), ...ToastTitles()], ["Settings*", "Pal-Windows.pak cannot be opened"]);
        Assert.deepEqual(Marked("data-needed"), ["Archive"]);
        Assert.equal(ToastText("Pal-Windows.pak cannot be opened"), Warning("Archive"));
        Assert.equal(TextBox("Archive").value, "Kept.Archive");
        Assert.equal(screen.queryByText(/again now/, { selector: ".shown-note" }) !== null, reason === "Changed");
        Assert.deepEqual(errors, []);
        told.add(Warning("Archive"));
        cleanup();
    }

    Assert.equal(told.size, reasons.length);
});

await test("files that wait for the permission keep the New Tab page, and one click asks for both", async context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const asked: (readonly string[])[] = [];
    let obstacle: GameFileObstacle | null = "NeedsPermission";
    const { Requests: requests, Tell: tell } = await StartApp({
        Files: {
            ...WithKeptFiles(() => Promise.resolve(obstacle)),

            /** Notes the files, for which the user gives the permission. */
            AskPermission(files) {
                asked.push(files.map(file => file.Text));
                obstacle = null;
                return Promise.resolve();
            },
        },
    });
    act(() => {
        context.mock.timers.tick(_longestToast);
    });
    Assert.deepEqual([...TabTitles(), ...ToastTitles()], ["New Tab*", "The browser needs your permission"]);
    act(() => {
        screen.getByRole("button", { name: AllowButtonName }).click();
    });
    Assert.deepEqual(asked, [["Kept.Archive", "Kept.Mappings"]]);
    await Settle();
    Assert.deepEqual([...TabTitles(), ...ToastTitles()], ["New Tab*"]);
    Assert.equal(requests.length, 1);
    tell({ Kind: "Loading", GameVersion: "1.0" });
    Assert.equal(ToastText("The game files work"), "Both files passed the test.");
});

await test("Setup offers the permission too, and a refusal leaves the files as they are", async () => {
    let count = 0;
    const { Tabs: tabs } = await StartApp({
        Files: {
            ...WithKeptFiles(() => Promise.resolve("NeedsPermission")),

            /** Counts the question, to which the user says no. */
            AskPermission() {
                count++;
                return Promise.resolve();
            },
        },
    });
    await CloseToast("The browser needs your permission");
    ShowSetup(tabs);
    Assert.deepEqual(ToastTitles(), []);
    Assert.equal(Status(), "The test starts once you allow the app to read the files.");
    await userEvent.click(screen.getByRole("button", { name: AllowButtonName }));
    await Settle();
    Assert.equal(count, 1);
    Assert.deepEqual(Marked("data-needed"), []);
    Assert.match(Warning("Mappings") ?? "", /asks for your permission/);
    Assert.deepEqual(ToastTitles(), []);
});

await test("Setup opens beside the tabs of the user when a look ends late", async () => {
    const { promise: look, resolve: endLook } = Promise.withResolvers<GameFileObstacle | null>();
    const { Tabs: tabs } = await StartApp({ Files: WithKeptFiles(() => look) });
    Assert.deepEqual([...TabTitles(), ...ToastTitles()], ["New Tab*"]);
    act(() => {
        tabs.SearchIn(1, "pal");
    });
    endLook("Missing");
    await Settle();
    Assert.deepEqual(TabTitles(), ["New Tab", "Settings*"]);
    Assert.equal(ToastTitles().length, 2);
});

await test("a look that never ends holds up neither the start nor another choice", async () => {
    const { Tabs: tabs, Requests: requests } = await StartApp({
        Files: WithKeptFiles(file =>
            file.Text.startsWith("Kept") ? new Promise(() => undefined) : Promise.resolve(null)),
    });
    ShowSetup(tabs);
    Assert.equal(Status(), "Checking whether the app can open the files.");
    await TypeBothPaths();
    Assert.equal(Status(), "Testing the files.");
    Assert.equal(requests.length, 1);
});

await test("the end of an old look changes nothing after the user chose another file", async () => {
    const { promise: look, resolve: endLook } = Promise.withResolvers<GameFileObstacle | null>();
    const { Tabs: tabs } = await StartApp({
        Files: WithKeptFiles(file => file.Text === "Kept.Archive" ? look : Promise.resolve(null)),
    });
    ShowSetup(tabs);
    await TypePath("Archive", "/a.pak");
    endLook("Missing");
    await Settle();
    Assert.deepEqual([Warning("Archive"), ...ToastTitles()], [null]);
    Assert.equal(TextBox("Archive").value, "/a.pak");
});

await test("an error of the host is logged and counts as a file that the app lacks or cannot open", async () => {
    const { Errors: errors } = await StartApp({
        Files: {
            ReadKept: name => name === "Archive"
                ? Promise.reject(new Error("damaged")) : Promise.resolve({ Text: "Kept" }),
            Check: () => Promise.reject(new Error("broken")),
        },
    });
    Assert.deepEqual(ToastTitles(), ["Pal-Windows.pak is missing", "Mappings.usmap cannot be opened"]);
    Assert.deepEqual(errors.map(String), ["Error: damaged", "Error: broken"]);
});