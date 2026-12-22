/** The words that the user agent of every browser and web view on a Mac holds. */
const _macWords = "Mac OS X";

/** Whether the page runs on a Mac. */
export function IsMac(): boolean {
    return navigator.userAgent.includes(_macWords);
}