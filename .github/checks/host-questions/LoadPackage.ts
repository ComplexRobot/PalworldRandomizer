import { createRequire } from "node:module";
import Path from "node:path";
import type * as playwrightCore from "playwright-core";
import type * as yaml from "yaml";
import { RendererFolder } from "./Paths.ts";

/** The packages of the renderer that the tests load, by their names. */
declare interface IPackages {
    /** The driver of the browsers. */
    readonly "playwright-core": typeof playwrightCore;

    /** The reader of YAML files. */
    readonly yaml: typeof yaml;
}

/** Loads the package from those of the renderer, whose lock file holds its version. */
export function LoadPackage<Name extends keyof IPackages>(name: Name): IPackages[Name] {
    const load: (name: Name) => IPackages[Name] = createRequire(Path.join(RendererFolder, "package.json"));
    return load(name);
}