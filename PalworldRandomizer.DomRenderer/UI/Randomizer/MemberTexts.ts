import type { MemberKind } from "./MemberKind.ts";

/** The names of the texts about the members of a kind. */
interface IMemberTextNames {
    /** What the search box finds. */
    readonly SearchHint: string;

    /** That nothing matches the search and the filters. */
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