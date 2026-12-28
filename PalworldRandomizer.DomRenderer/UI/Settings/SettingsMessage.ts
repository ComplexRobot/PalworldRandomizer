import { IsSecurityError } from "../../Renderer/IsSecurityError.ts";
import type { IUIHost } from "../Host/IUIHost.js";
import { TextOf, TextWith } from "../Texts/Texts.ts";
import type { IToastContent } from "../Toasts/IToastContent.ts";

/** The toast with the title and the text about the file with settings, which stays until the user closes it. */
function SettingsMessage(titleName: string, textName: string, fileName: string): IToastContent {
    return {
        Title: texts => TextOf(texts, titleName),
        Text: texts => TextWith(texts, textName, fileName),
        Important: true,
    };
}

/** The message about a file with settings that could not be read. */
export function UnreadableMessage(textName: string, fileName: string): IToastContent {
    return SettingsMessage("UnreadableSettingsTitle", textName, fileName);
}

/** The message about a file with settings that could not be saved. */
export function UnsavedMessage(textName: string, fileName: string): IToastContent {
    return SettingsMessage("UnsavedSettingsTitle", textName, fileName);
}

/**
 * Whether the error of a setting comes from a browser that blocks the storage of the page and .NET with it. The message
 * about .NET then names the cure of both.
 */
export function IsBlocked(host: IUIHost, error: unknown): boolean {
    return host.DotNet === "Blocked" && error instanceof Error && IsSecurityError(error.cause);
}