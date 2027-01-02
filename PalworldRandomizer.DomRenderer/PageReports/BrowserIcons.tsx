import { flushSync } from "react-dom";
import { createRoot } from "react-dom/client";
import { IconStore } from "../Browser/IconStore.ts";
import { GameIcon } from "../UI/Icons/GameIcon.tsx";
import { IconPictures } from "../UI/Icons/IconPictures.ts";
import { ShownIcon } from "./ShownIcon.ts";

/** The text in the place of an icon without a picture. */
const _noPicture = "no picture";

/** The icons that a check had the page draw. */
interface IDrawnIcons {
    /** What shows for each icon now, in their order, as ShownIcon tells it. A text is empty during the read. */
    readonly Shown: () => readonly string[];

    /** Reads the icons anew, as the app does after each loading. */
    readonly Renew: () => void;
}

/**
 * Draws the icons of the names from the database of the browser below the app, with the code of the app. The checks
 * alone load it, in a page with real pictures and the real rules of the browser, and no host publishes it. An icon that
 * cannot be read is no error of the check, which asks what shows then.
 */
export function DrawBrowserIcons(names: readonly string[]): IDrawnIcons {
    const icons = new IconPictures(new IconStore(window, reportError), error => {
        console.debug(`The check cannot read an icon: ${String(error)}`);
    });
    const list = document.createElement("div");
    list.style.position = "fixed";
    document.body.append(list);
    flushSync(() => {
        createRoot(list).render(names.map(name =>
            <GameIcon key={name} Icons={icons} Name={name}>{_noPicture}</GameIcon>));
    });
    return {
        Shown: () => Array.from(list.children, ShownIcon),

        /** Reads each icon. */
        Renew() {
            icons.Renew();
        },
    };
}