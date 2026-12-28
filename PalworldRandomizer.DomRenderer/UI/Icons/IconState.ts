/** What the app knows of the picture of an icon. */
export type IconState = {
    /** The app has not read the icon yet. */
    readonly Kind: "Reading";
} | {
    /** The app has no icon with the name, or one that it cannot read or the browser cannot draw. */
    readonly Kind: "Missing";
} | {
    /** The app has read the icon. */
    readonly Kind: "Read";

    /** The address of the picture for an image element, which can end once nothing follows the icon. */
    readonly Address: string;
};