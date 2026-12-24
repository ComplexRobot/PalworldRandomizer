import { createRequire } from "node:module";
import type * as jsdom from "jsdom";

/** Whether the module is the package jsdom. */
function IsJsdom(module: unknown): module is typeof jsdom {
    return typeof module === "object" && module !== null && "JSDOM" in module;
}

/**
 * The package jsdom. The require of Node.js loads it, because jiti, which loads the TypeScript files, would evaluate
 * the CommonJS files of jsdom itself and break the circular requires among them.
 */
export function Jsdom(): typeof jsdom {
    const module: unknown = createRequire(import.meta.url)("jsdom");

    if (!IsJsdom(module)) {
        throw new Error("The package jsdom exports no JSDOM.");
    }

    return module;
}