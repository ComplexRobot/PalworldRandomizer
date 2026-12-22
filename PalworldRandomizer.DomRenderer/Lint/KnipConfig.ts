import type { KnipConfiguration } from "knip";
import { EntryPoints } from "./EntryPoints.ts";

/**
 * The configuration of knip that reports each module of the folder that none of the entry points, given as paths or
 * patterns relative to the folder, reaches. An entry point that matches no file fails knip too. The plugins of knip are
 * off, so that only the entry points count.
 */
export function KnipConfigOf(entryPoints: readonly string[]): KnipConfiguration {
    return {
        entry: [...entryPoints],
        project: ["**/*.{ts,tsx}"],
        include: ["files"],
        treatConfigHintsAsErrors: true,
        eslint: false,
        node: false,
        typescript: false,
    };
}

export default KnipConfigOf(EntryPoints);