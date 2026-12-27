import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IDockedPart } from "./IDockedPart.ts";

/** The part of the name as the user reads it: by its title, or as the main part when it has none. */
export function NameOfPart(parts: readonly IDockedPart[], name: string, texts: Texts): string {
    return parts.find(part => part.Name === name)?.Title ?? TextOf(texts, "MainPartName");
}