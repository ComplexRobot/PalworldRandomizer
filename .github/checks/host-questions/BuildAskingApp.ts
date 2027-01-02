// Usage: node .github/checks/host-questions/BuildAskingApp.ts <folder for Cargo>, once the publish of the desktop app
// has made its page and the settings of its host
// Builds the desktop host again with a page whose script asks the questions in the place of the UI. The folder for
// Cargo is the one in which the publish built its host or a copy of it. The published app stays as it is. The app of
// the questions has the same Rust code, settings, capabilities, policy and .NET program. It differs from the published
// one in the script Host.js, which holds the questions and not the UI, in a script at the start of the page that notes
// what the policy blocks, and in the optimization of its own crate, which is left out to shorten the link step.
import { execFileSync } from "node:child_process";
import { copyFileSync, cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import Path from "node:path";
import { FieldsOf } from "../../../PalworldRandomizer.DomRenderer/Renderer/MessageFields.ts";
import { AskingApp } from "./AskingApp.ts";
import { BundleQuestions, PolicyWatch } from "./BundleQuestions.ts";
import { CargoFolder, HostFolder, ProgramEnding, UnoptimizedHost, WorkFolder } from "./Paths.ts";

/** The milliseconds that Cargo has for the build. system_checks.py ends the whole step after ten minutes. */
const _buildLimit = 450_000;

/** The start of the head of the page, before every tag in it. */
const _head = "<head>";

/** The script that notes what the policy blocks, by its name in the page. */
const _policyWatch = "WatchPolicy.js";

/** Has the copied page load the script first that notes what the policy blocks. */
function WatchPolicy(page: string): void {
    const path = Path.join(page, "index.html");
    const text = readFileSync(path, "utf8");

    if (!text.includes(_head)) {
        throw new Error(`${path} does not hold ${_head}.`);
    }

    copyFileSync(BundleQuestions(PolicyWatch), Path.join(page, _policyWatch));
    writeFileSync(path, text.replace(_head, `${_head}<script src="${_policyWatch}"></script>`));
}

/** Copies the page of the published app and puts the scripts of the questions into the copy. */
function MakePage(built: string, page: string): void {
    rmSync(page, { recursive: true, force: true });
    cpSync(Path.join(built, "page"), page, { recursive: true });
    copyFileSync(BundleQuestions("Tauri/Host.ts"), Path.join(page, "Host.js"));
    WatchPolicy(page);
}

/** The settings that the publish of the app handed to Tauri, with the page of the questions as their page. */
function HostSettings(built: string, page: string): string {
    const settings = FieldsOf(JSON.parse(readFileSync(Path.join(built, "HostSettings.json"), "utf8")));
    // Tauri takes a path that starts with the letter of a drive for an address.
    const folder = Path.relative(HostFolder, page).replaceAll("\\", "/");
    return JSON.stringify(Object.fromEntries([
        ...Object.entries(settings), ["build", Object.fromEntries([["frontendDist", folder]])],
    ]));
}

/** Builds the host with the page in the folder. */
function BuildHost(built: string, page: string, folder: string): void {
    execFileSync("cargo", ["build", "--release", "--locked", "--config", UnoptimizedHost, "--target-dir", folder],
        {
            cwd: HostFolder, stdio: "inherit", timeout: _buildLimit,
            env: { ...process.env, TAURI_CONFIG: HostSettings(built, page) },
        });
}

/** Builds the app that asks with the folder of Cargo. */
function BuildAskingApp(cargoFolder: string | undefined): void {
    if (cargoFolder === undefined) {
        throw new Error("Usage: node BuildAskingApp.ts <folder for Cargo>");
    }

    const folder = Path.resolve(cargoFolder);
    const built = Path.dirname(CargoFolder);
    const page = Path.join(WorkFolder, "page");
    mkdirSync(WorkFolder, { recursive: true });
    MakePage(built, page);
    BuildHost(built, page, folder);
    copyFileSync(Path.join(folder, `release/PalworldRandomizer${ProgramEnding}`), AskingApp);
}

BuildAskingApp(process.argv[2]);