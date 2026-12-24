import { type ReactNode, useEffect } from "react";
import type { IHostWindow } from "../Host/IHostWindow.js";

/** What the title of the window says and where it shows. */
interface IWindowTitleProperties {
    /** The title. */
    readonly Title: string;

    /** The window of the host, or null where the browser draws the window itself. */
    readonly Window: Pick<IHostWindow, "SetTitle"> | null;
}

/** The title of the page, which React puts before the one that index.html holds. The window of the host gets it too. */
export function WindowTitle(properties: IWindowTitleProperties): ReactNode {
    const { Title: title, Window: frame } = properties;
    useEffect(() => {
        frame?.SetTitle(title);
    }, [frame, title]);
    return <title>{title}</title>;
}