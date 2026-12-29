import type { IGameWords } from "../Host/IGameWords.js";
import { TextOf, type Texts, TextWith } from "../Texts/Texts.ts";
import type { FilterChoice } from "./FilterChoice.ts";
import type { FilterName } from "./FilterName.ts";
import type { IFilterValue } from "./IFilterValue.ts";
import type { IMemberFilter } from "./IMemberFilter.ts";
import type { MemberOrder } from "./MemberOrder.ts";

/** The heading of the filter: the word of the game, or else a text of the UI. */
export function FilterHeading(filter: IMemberFilter, texts: Texts): string {
    return filter.Heading ?? TextOf(texts, `${filter.Name}FilterName`);
}

/** The name of the value among those of its filter: the word of the game, or else a text of the UI. */
export function ValueName(value: IFilterValue, texts: Texts): string {
    return value.Word ?? TextOf(texts, `${value.Value}ValueName`);
}

/** The name of the value where the heading of its filter does not show, so that a number says what it means. */
export function FullValueName(filter: FilterName, value: IFilterValue, texts: Texts): string {
    const name = ValueName(value, texts);
    return filter === "Rarity" || filter === "Level" ? TextWith(texts, `${filter}Text`, name) : name;
}

/** What the filter does with the value of the name now, where null is for a value without a choice. */
export function ChoiceName(name: string, choice: FilterChoice | null, texts: Texts): string {
    return TextWith(texts, `${choice ?? "No"}ChoiceName`, name);
}

/** The name of the order: the word of the game for a button that sorts, or else a text of the UI. */
export function OrderName(order: MemberOrder, words: IGameWords | undefined, texts: Texts): string {
    const gameWords: Partial<Record<MemberOrder, string | null | undefined>> = {
        Palpedia: words?.PalpediaNumber, Level: words?.Level,
    };
    return gameWords[order] ?? TextOf(texts, `${order}OrderName`);
}