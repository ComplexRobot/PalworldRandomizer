import type { IGameWords } from "../Host/IGameWords.js";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IListedMember } from "./IListedMember.ts";
import type { IMarkWord } from "./IMarkWord.ts";
import type { IMemberMarks } from "./IMemberMarks.ts";

/** The word of the game in the language of the code, or the text of the UI when the game lacks the word. */
function MarkWord(word: string | null | undefined, code: string, text: string): IMarkWord {
    return typeof word === "string" ? { Text: word, Language: code } : { Text: text, Language: null };
}

/**
 * The marks with the symbol of the game and its words in the language of the code, and with the texts of the UI for the
 * words that it lacks.
 */
export function MarksOf(alphaIcon: string | null, words: IGameWords | undefined, code: string,
    texts: Texts): IMemberMarks {
    return {
        AlphaIcon: alphaIcon,
        Alpha: MarkWord(words?.Alpha, code, TextOf(texts, "AlphaValueName")),
        Kinds: {
            Predator: MarkWord(words?.Predator, code, TextOf(texts, "PredatorKindName")),
            HumanBoss: MarkWord(words?.HumanBoss, code, TextOf(texts, "HumanBossKindName")),
            TowerBoss: MarkWord(words?.TowerBoss, code, TextOf(texts, "TowerBossKindName")),
        },
    };
}

/** The words that the tile of the member shows: that for an alpha only without its symbol, and that for its kind. */
export function ShownWords(member: IListedMember, marks: IMemberMarks): readonly IMarkWord[] {
    const alpha = member.IsBoss && marks.AlphaIcon === null ? [marks.Alpha] : [];
    return member.Kind === null ? alpha : [...alpha, marks.Kinds[member.Kind]];
}

/** Everything that the tile of the member says, as a screen reader tells it. */
export function MemberLabel(member: IListedMember, marks: IMemberMarks): string {
    const parts = [member.Title, member.Symbol, member.IsBoss ? marks.Alpha.Text : null,
        member.Kind === null ? null : marks.Kinds[member.Kind].Text, ...member.Elements.map(({ Word: word }) => word)];
    return parts.filter(part => part !== null).join(", ");
}