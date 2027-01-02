import { execFileSync } from "node:child_process";
import Path from "node:path";
import { RendererFolder } from "./Paths.ts";
import { PreparationLimit } from "./PreparationLimit.ts";

/** The module that starts the UI, whose place the script of the questions takes. */
const _replaced = "UI/StartUI.tsx";

/** The folder of the scripts of the questions, from the folder of the renderer. */
const _scripts = "../.github/checks/host-questions/page";

/** The script of the questions. */
const _questions = `${_scripts}/AskHost.ts`;

/** The script that notes what the policy of the page blocks. */
export const PolicyWatch = `${_scripts}/WatchPolicy.ts`;

/**
 * Bundles the entry, a module from the folder of the renderer, into the folder as the build of the app does, with the
 * script of the questions in the place of the UI, or that script alone for null. Gives the path of the bundle. The
 * build of the app or npm has to have installed the packages before.
 */
export function BundleQuestions(entry: string | null, folder: string): string {
    const module = entry ?? _questions;
    execFileSync(process.execPath, ["Bundling/Bundle.ts", "--replace", `${_replaced}=${_questions}`, "--outdir", folder,
        module], { cwd: RendererFolder, stdio: "inherit", timeout: PreparationLimit });
    // The bundler writes the folder above its own under another name.
    return Path.join(folder, module.replace("..", "_.._").replace(/\.ts$/, ".js"));
}