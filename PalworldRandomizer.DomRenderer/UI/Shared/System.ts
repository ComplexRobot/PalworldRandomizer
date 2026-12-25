/** The words that the user agent of every browser and web view on a Mac, an iPhone or an iPad holds. */
const _macWords = "Mac OS X";

/** The words that the user agent of every browser and web view on Windows holds. */
const _windowsWords = "Windows NT";

/** The word that the user agent of every browser and web view on Linux holds. */
const _linuxWord = "Linux";

/** Whether the page runs on a Mac, or on an iPhone or an iPad, whose keyboards have the Command key too. */
export function IsMac(): boolean {
    return navigator.userAgent.includes(_macWords);
}

/** Whether the page runs on Windows. */
export function IsWindows(): boolean {
    return navigator.userAgent.includes(_windowsWords);
}

/** Whether the page runs on Linux. */
export function IsLinux(): boolean {
    return navigator.userAgent.includes(_linuxWord);
}