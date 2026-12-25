import type { DotNetObstacle } from "../Host/DotNetObstacle.js";
import { TextOf } from "../Texts/Texts.ts";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";

/** Shows a toast that stays until the user closes it. It says why .NET does not run, and what the user can do. */
export function ShowMissingDotNet(obstacle: DotNetObstacle, toasts: IToastCommands): void {
    toasts.Show({
        Title: texts => TextOf(texts, obstacle === "Blocked" ? "DotNetBlockedTitle" : "DotNetMissingTitle"),
        Text: texts => TextOf(texts, `DotNet${obstacle}Text`),
        Important: true,
    });
}