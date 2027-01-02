import { readFileSync } from "node:fs";
import Path from "node:path";

/** The folder of the repo. */
const _repo = Path.resolve(import.meta.dirname, "../../..");

/** The folder of the renderer, from which the bundler runs. */
export const RendererFolder = Path.join(_repo, "PalworldRandomizer.DomRenderer");

/** The folder of the desktop host. */
export const HostFolder = Path.join(_repo, "PalworldRandomizer.Desktop");

/** The folder in which the publish of the desktop app has Cargo build the host. */
export const CargoFolder =
    Path.join(_repo, readFileSync(Path.join(import.meta.dirname, "../CargoFolder.txt"), "utf8").trim());

/** The setting of Cargo that leaves the crate of the host unoptimized. */
export const UnoptimizedHost = readFileSync(Path.join(import.meta.dirname, "../UnoptimizedHost.txt"), "utf8").trim();

/** The script that writes the made-up game files into a folder. */
export const GameFileScript = Path.join(import.meta.dirname, "../made_up_game_files.py");

/** The folder in which the questions build and write everything: the app that asks, or its script, and the files. */
export const WorkFolder = Path.join(_repo, ".build/host-questions");

/** The folder of the page of the published browser version. */
export const BrowserPageFolder = Path.join(_repo, ".publish/Browser/wwwroot");

/** The ending of a program on this system. */
export const ProgramEnding = process.platform === "win32" ? ".exe" : "";