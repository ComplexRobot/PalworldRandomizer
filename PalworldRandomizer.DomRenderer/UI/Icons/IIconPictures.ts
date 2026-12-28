import type { IconState } from "./IconState.ts";

/** The pictures of the game's icons, as components show them. All that show the same icon share one picture. */
export interface IIconPictures {
    /** What the app knows of the icon with the name now. This stays the same object until it changes. */
    StateOf(name: string): IconState;

    /**
     * Reads the icon with the name unless it is in memory, and calls the function after each change of its state until
     * the returned call. Each component gives a function of its own.
     */
    Follow(name: string, changed: () => void): () => void;

    /** Notes that the browser cannot draw the picture at the address, which was read from the icon with the name. */
    Refuse(name: string, address: string): void;
}