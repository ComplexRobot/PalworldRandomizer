import { readFileSync } from "node:fs";
import { stripTypeScriptTypes } from "node:module";

/** The script that puts the probe into a page. */
export function ReadPageScript(): string {
    const source = readFileSync(new URL("PageScript.ts", import.meta.url), "utf8");
    return `(() => {${stripTypeScriptTypes(source)}\n})();`;
}