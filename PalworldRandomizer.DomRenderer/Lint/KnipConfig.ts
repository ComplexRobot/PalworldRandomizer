import type { KnipConfiguration } from "knip";
import { EntryPoints } from "./EntryPoints.ts";

/**
 * The npm packages that are used without an import: the build and its checks run eslint-formatter-visualstudio,
 * global-jsdom and typescript-7, the project file copies the fonts of @fontsource/inter, the license tool reads the
 * texts of spdx-license-list, and the tests in .github/checks load playwright-core.
 */
const _packagesUsedByPath: readonly string[] = [
    "@fontsource/inter",
    "eslint-formatter-visualstudio",
    "global-jsdom",
    "playwright-core",
    "spdx-license-list",
    "typescript-7",
];

/**
 * The configuration of knip that reports each module of the folder that none of the entry points, given as paths or
 * patterns relative to the folder, reaches, each export and type of the others that no other module imports, and each
 * npm package of package.json that no module imports and that is not among the packages given. An entry point that
 * matches no file fails knip too, and so does a package given that knip does not report. The plugins of knip are off,
 * so that only the entry points count.
 */
export function KnipConfigOf(entryPoints: readonly string[], usedPackages: readonly string[]): KnipConfiguration {
    return {
        entry: [...entryPoints],
        project: ["**/*.{ts,tsx}"],
        include: ["files", "exports", "types", "dependencies"],
        ignoreDependencies: [...usedPackages],
        treatConfigHintsAsErrors: true,
        eslint: false,
        node: false,
        typescript: false,
    };
}

export default KnipConfigOf(EntryPoints, _packagesUsedByPath);