import { ErrorText } from "../../Renderer/ErrorText.ts";
import type { IGameFilesCommands } from "../GameFiles/IGameFilesCommands.ts";
import type { GameDataState } from "../Host/GameDataState.js";
import type { IUIHost } from "../Host/IUIHost.js";
import { IconPictures } from "./IconPictures.ts";
import type { IIconPictures } from "./IIconPictures.ts";

/**
 * The states with which .NET ends its work on the game files. A loading that fails or stops can have saved some icons,
 * and so can one that a refused file ended.
 */
const _endStates: readonly GameDataState["Kind"][] = ["Ready", "LoadingFailed", "Refused", "Stopped"];

/** The pictures of the icons of the host, which the app reads anew each time .NET ended its work on the game files. */
export function StartIcons(host: IUIHost, files: Pick<IGameFilesCommands, "State"> | null): IIconPictures {
    const icons = new IconPictures(host.Icons, error => {
        host.ReportError(ErrorText(error));
    });
    files?.State.subscribe(({ Test: test }, { Test: before }) => {
        const state = test?.State ?? null;

        if (state !== null && state !== before?.State && _endStates.includes(state.Kind)) {
            icons.Renew();
        }
    });
    return icons;
}