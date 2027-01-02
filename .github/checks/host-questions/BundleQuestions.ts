import { execFileSync } from "node:child_process";
import Path from "node:path";
import { RendererFolder, WorkFolder } from "./Paths.ts";
import { PreparationLimit } from "./PreparationLimit.ts";

/** The module that starts the UI, whose place the script of the questions takes. */
const _replaced = "UI/StartUI.tsx";

/** The folder of the scripts of the questions, from the folder of the renderer. */
const _scripts = "../.github/checks/host-questions/page";

/** The script of the questions. */
export const QuestionScript = `${_scripts}/AskHost.ts`;

/** The folder into which the bundles go. */
const _bundles = Path.join(WorkFolder, "scripts");

/** The script that notes what the policy of the page blocks. */
export const PolicyWatch = `${_scripts}/WatchPolicy.ts`;

/**
 * Bundles the module, whose path starts at the folder of the renderer, as the build of the app does, with the script of
 * the questions in the place of the UI. Gives the path of the bundle. The build of the app or npm has to have installed
 * the packages before.
 */
export function BundleQuestions(module: string): string {
    execFileSync(process.execPath, ["Bundling/Bundle.ts", "--replace", `${_replaced}=${QuestionScript}`,
        "--outdir", _bundles, module], { cwd: RendererFolder, stdio: "inherit", timeout: PreparationLimit });
    // The bundler writes the folder above its own under another name.
    return Path.join(_bundles, module.replace("..", "_.._").replace(/\.ts$/, ".js"));
}