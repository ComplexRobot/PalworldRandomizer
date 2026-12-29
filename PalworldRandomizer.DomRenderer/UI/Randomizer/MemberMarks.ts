import type { IGameWords } from "../Host/IGameWords.js";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IListedMember } from "./IListedMember.ts";
import type { IMemberMarks } from "./IMemberMarks.ts";

/** The marks with the symbol and the words of the game, and with the texts of the UI for the words that it lacks. */
export function MarksOf(alphaIcon: string | null, words: IGameWords | undefined, texts: Texts): IMemberMarks {
    return {
        AlphaIcon: alphaIcon,
        Alpha: words?.Alpha ?? TextOf(texts, "AlphaValueName"),
        Kinds: {
            Predator: words?.Predator ?? TextOf(texts, "PredatorKindName"),
            HumanBoss: words?.HumanBoss ?? TextOf(texts, "HumanBossKindName"),
            TowerBoss: words?.TowerBoss ?? TextOf(texts, "TowerBossKindName"),
        },
    };
}

/** The words that the tile of the member shows: that for an alpha only without its symbol, and that for its kind. */
export function ShownWords(member: IListedMember, marks: IMemberMarks): readonly string[] {
    const alpha = member.IsBoss && marks.AlphaIcon === null ? [marks.Alpha] : [];
    return member.Kind === null ? alpha : [...alpha, marks.Kinds[member.Kind]];
}

/** Everything that the tile of the member says, as a screen reader tells it. */
export function MemberLabel(member: IListedMember, marks: IMemberMarks): string {
    const parts = [member.Title, member.Symbol, member.IsBoss ? marks.Alpha : null,
        member.Kind === null ? null : marks.Kinds[member.Kind]];
    return parts.filter(part => part !== null).join(", ");
}