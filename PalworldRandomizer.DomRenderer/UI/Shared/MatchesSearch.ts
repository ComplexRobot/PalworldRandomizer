/**
 * The test whether a text holds the searched one. Neither spaces around the searched text count nor the case of the
 * letters, whatever the language of the system. Every text holds an empty one.
 */
export function MatchesSearch(searchText: string): (text: string) => boolean {
    const searched = searchText.trim().toLowerCase();
    return text => text.toLowerCase().includes(searched);
}