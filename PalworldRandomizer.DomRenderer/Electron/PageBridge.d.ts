/** The colors and the height of the window buttons that the Electron host draws over the right end of the page. */
export interface IButtonStyle {
    /** The CSS color behind the buttons. */
    readonly Color: string;

    /** The CSS color of the symbols on the buttons. */
    readonly SymbolColor: string;

    /** The height of the buttons in pixels. */
    readonly Height: number;
}

/** The calls that the preload script of the Electron host gives the page as the property PalworldHost of its window. */
export interface IPageBridge {
    /** Hands the main process the text of a report message. */
    Send(message: string): void;

    /** Hands the main process the text of a query message and returns the text of its decision in the same call. */
    Ask(message: string): string;

    /** Hands the main process the text of an error that the page met. */
    Fail(text: string): void;

    /** Has the main process draw the window buttons in the style. */
    Restyle(style: IButtonStyle): void;

    /** Hands each update message of the main process to the call, starting with those it held back until now. */
    Listen(apply: (message: string) => void): void;
}

declare global {
    /** The window of the page, which holds the calls of the preload script. */
    interface Window {
        /** The calls of the preload script. */
        readonly PalworldHost: IPageBridge;
    }
}
