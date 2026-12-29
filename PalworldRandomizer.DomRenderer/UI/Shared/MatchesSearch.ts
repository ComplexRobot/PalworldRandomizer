/** The separate sign for the dot over a letter. */
const _separateDot = "\u0307";

/** The small i without a dot. */
const _dotlessI = "\u0131";

/**
 * The text as the search compares it: in lower case, whatever the language of the system, and with a usual space in the
 * place of any other kind, such as the no-break space in French names. Turkish has an i with and one without a dot in
 * both cases, and all four count as the same letter. The lower case of the capital with a dot is an i and the separate
 * sign for the dot, which goes. That of the capital without a dot is a usual i, so the small one without a dot becomes
 * one.
 */
function ComparedText(text: string): string {
    return text.toLowerCase().replaceAll(_separateDot, "").replaceAll(_dotlessI, "i").replaceAll(/\s/gu, " ");
}

/**
 * The test whether a text holds the searched one. Neither spaces around the searched text count nor the case of the
 * letters or the kind of a space. Every text holds an empty one.
 */
export function MatchesSearch(searchText: string): (text: string) => boolean {
    const searched = ComparedText(searchText).trim();
    return text => ComparedText(text).includes(searched);
}