import type { IGameWords } from "../Host/IGameWords.js";
import type { IIconPictures } from "../Icons/IIconPictures.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { IMemberFacts } from "./IMemberFacts.ts";
import type { IMemberQuery } from "./IMemberQuery.ts";
import type { QueryChange } from "./QueryChange.ts";

/** What the controls of a list for its search, its order and its filters share. */
export interface IMemberTools {
    /** The orders and the filters that the list offers. */
    readonly Facts: IMemberFacts;

    /** What the user set. */
    readonly Query: IMemberQuery;

    /** The words of the game in the language of the app, or undefined when it has none. */
    readonly Words: IGameWords | undefined;

    /** The pictures of the icons. */
    readonly Icons: IIconPictures;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Takes what the user changed. */
    readonly OnChange: (change: QueryChange) => void;
}