import { Shortened } from "./Shortened.ts";

/** The text in the form in which a command of GitHub Actions takes it. */
function EscapeText(text: string): string {
    return text.replaceAll("%", "%25").replaceAll("\r", "%0D").replaceAll("\n", "%0A");
}

/** Prints the text, or its start and its end when it is long, as an error that GitHub shows on the page of the run. */
export function PrintError(title: string, text: string): void {
    const escaped = EscapeText(title).replaceAll(":", "%3A").replaceAll(",", "%2C");
    console.log(`::error title=${escaped}::${EscapeText(Shortened(text))}`);
}