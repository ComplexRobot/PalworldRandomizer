// Usage: node .github/checks/host-questions/BuildAskingApp.ts, after the publish of the desktop app
// Builds the desktop host again, in the folder in which Cargo built the published one, with a page whose script asks
// the questions in the place of the UI. The published app stays as it is. The app of the questions has the same Rust
// code, settings, capabilities, policy and .NET program. It differs from the published one in the script Host.js, which
// holds the questions and not the UI, and in the optimization of its own crate, without which the link step takes a
// quarter of its time.
import { execFileSync } from "node:child_process";
import { copyFileSync, cpSync, mkdirSync, readFileSync, rmSync } from "node:fs";
import Path from "node:path";
import { AskingApp } from "./AskingApp.ts";
import { BundleQuestions } from "./BundleQuestions.ts";
import { IsObject } from "./IsObject.ts";
import { CargoFolder, HostFolder, ProgramEnding, QuestionFolderPath } from "./Paths.ts";

/** The setting of Cargo that builds the crate of the host without optimization. */
const _unoptimized = "profile.release.package.\"palworld-randomizer\".opt-level=0";

/** Copies the page of the published app and puts the script with the questions into the copy. */
function MakePage(built: string, page: string): void {
    rmSync(page, { recursive: true, force: true });
    cpSync(Path.join(built, "page"), page, { recursive: true });
    const scripts = Path.join(QuestionFolderPath, "scripts");
    copyFileSync(BundleQuestions("Tauri/Host.ts", scripts), Path.join(page, "Host.js"));
}

/** The settings that the publish of the app handed to Tauri, with the page of the questions as their page. */
function HostSettings(built: string, page: string): string {
    const settings: unknown = JSON.parse(readFileSync(Path.join(built, "HostSettings.json"), "utf8"));

    if (!IsObject(settings)) {
        throw new TypeError("The publish of the app left no settings of its host.");
    }

    // Tauri takes a path that starts with the letter of a drive for an address.
    const folder = Path.relative(HostFolder, page).replaceAll("\\", "/");
    return JSON.stringify(Object.fromEntries([
        ...Object.entries(settings), ["build", Object.fromEntries([["frontendDist", folder]])],
    ]));
}

/** Builds the host with the page. */
function BuildHost(built: string, page: string): void {
    execFileSync("cargo", ["build", "--release", "--locked", "--config", _unoptimized, "--target-dir", CargoFolder],
        { cwd: HostFolder, stdio: "inherit", env: { ...process.env, TAURI_CONFIG: HostSettings(built, page) } });
}

/** Builds the app that asks. */
function BuildAskingApp(): void {
    const built = Path.dirname(CargoFolder);
    const page = Path.join(QuestionFolderPath, "page");
    mkdirSync(QuestionFolderPath, { recursive: true });
    MakePage(built, page);
    BuildHost(built, page);
    copyFileSync(Path.join(CargoFolder, `release/PalworldRandomizer${ProgramEnding}`), AskingApp);
}

BuildAskingApp();