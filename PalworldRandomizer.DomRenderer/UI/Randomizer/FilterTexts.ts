import type { IGameWords } from "../Host/IGameWords.js";
import { TextOf, type Texts, TextWith } from "../Texts/Texts.ts";
import type { IActiveFilter } from "./IActiveFilter.ts";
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

/** The name of the active filter where its heading does not show, so that a number says what it means. */
export function ActiveFilterName({ Filter: filter, Value: value }: IActiveFilter, texts: Texts): string {
    const name = ValueName(value, texts);
    return filter === "Rarity" || filter === "Level" ? TextWith(texts, `${filter}Text`, name) : name;
}

/** The name of the order: the word of the game for a button that sorts, or else a text of the UI. */
export function OrderName(order: MemberOrder, words: IGameWords | undefined, texts: Texts): string {
    const gameWords: Partial<Record<MemberOrder, string | null | undefined>> = {
        Palpedia: words?.PalpediaNumber, Level: words?.Level,
    };
    return gameWords[order] ?? TextOf(texts, `${order}OrderName`);
}