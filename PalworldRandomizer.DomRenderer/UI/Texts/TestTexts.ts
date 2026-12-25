import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { Texts } from "./Texts.ts";

/** The English texts, which add the name of each text to the list when it is read. */
export function NotedTexts(names: (string | symbol)[]): Texts {
    return new Proxy<Texts>(EnglishTexts, {
        /** The text of the name, which the list notes. */
        get(target, name) {
            names.push(name);
            return Reflect.get(target, name) as unknown;
        },
    });
}