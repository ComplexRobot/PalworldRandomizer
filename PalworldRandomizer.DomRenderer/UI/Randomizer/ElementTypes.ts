import type { IGameLists } from "../Host/IGameLists.js";
import type { IGameWords } from "../Host/IGameWords.js";
import type { IListedElement } from "./IListedElement.ts";

/** The symbol of an element type on a tile. */
interface IElementSymbol {
    /** The word for the type. */
    readonly Word: string;

    /** The name under which .NET saved the symbol. */
    readonly Icon: string;
}

/** The element type of the name with its symbol, and with its word among these words of the game. */
export function ListedElementOf(name: string, lists: IGameLists, words: IGameWords | null): IListedElement {
    return {
        Word: words?.Elements.get(name) ?? name,
        Icon: lists.ElementTypes.find(type => type.Name === name)?.Icon ?? null,
    };
}

/** The symbols of the element types. A type without one is left out. */
export function ElementSymbolsOf(elements: readonly IListedElement[]): readonly IElementSymbol[] {
    return elements.flatMap(({ Word: word, Icon: icon }) => icon === null ? [] : [{ Word: word, Icon: icon }]);
}