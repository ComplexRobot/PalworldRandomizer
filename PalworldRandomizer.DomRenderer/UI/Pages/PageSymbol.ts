import type { SymbolName } from "../Shared/SymbolText.tsx";
import type { PageName } from "./PageName.ts";

/** The name of the symbol of each page. */
const _symbols: Readonly<Record<PageName, SymbolName>> = {
    NewTab: "Grid",
    RandomizerSettings: "Options",
    RandomizerGenerate: "ArrowShuffle",
    SpawnEditor: "Code",
    Settings: "Settings",
};

/** The name of the symbol of the page. */
export function PageSymbol(page: PageName): SymbolName {
    return _symbols[page];
}