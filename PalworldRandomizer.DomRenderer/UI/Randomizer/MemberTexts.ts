import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IListedMember } from "./IListedMember.ts";
import type { MemberKind } from "./MemberKind.ts";

/** The names of the texts about the members of a kind. */
interface IMemberTextNames {
    /** What the search box finds. */
    readonly SearchHint: string;

    /** That nothing matches the search. */
    readonly NoMatch: string;

    /** That the single choices need the game files. */
    readonly MissingGame: string;
}

/** The names of the texts about areas. */
const _areaTexts: IMemberTextNames = {
    SearchHint: "SearchAreasHint", NoMatch: "NoMatchingAreas", MissingGame: "AreasNeedGameText",
};

/** The names of the texts about characters. */
const _characterTexts: IMemberTextNames = {
    SearchHint: "SearchCharactersHint", NoMatch: "NoMatchingCharacters", MissingGame: "CharactersNeedGameText",
};

/** The names of the texts about the members of the kind. */
export function MemberTextNames(kind: MemberKind): IMemberTextNames {
    return kind === "areas" ? _areaTexts : _characterTexts;
}

/** The marker of the member, or null when it is no boss. */
export function MarkerOf(member: IListedMember, texts: Texts): string | null {
    return member.IsBoss ? TextOf(texts, "BossMarker") : null;
}

/** Everything that the tile of the member says, as a screen reader tells it. */
export function MemberLabel(member: IListedMember, texts: Texts): string {
    return [member.Title, member.Symbol, MarkerOf(member, texts)].filter(part => part !== null).join(", ");
}