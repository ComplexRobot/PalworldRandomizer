/** The word that the user agent of Firefox holds. */
const _firefoxWord = "Firefox/";

/** Whether the page runs in Firefox. */
export function IsFirefox(): boolean {
    return navigator.userAgent.includes(_firefoxWord);
}