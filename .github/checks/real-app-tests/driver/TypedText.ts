import type { InputStep } from "./InputStep.ts";

/** The key of each sign that a keyboard of the United States types only with Shift. */
const _shiftedSigns: ReadonlyMap<string, string> = new Map([["_", "-"], [":", ";"], ["~", "`"], ["+", "="],
    ["|", "\\"], ["\"", "'"]]);

/** The steps that press the key while the modifiers are down. */
export function ChordSteps(modifiers: readonly string[], key: string): readonly InputStep[] {
    return [...modifiers.map(modifier => ({ Press: modifier })), { Press: key }, { Release: key },
        ...modifiers.toReversed().map(modifier => ({ Release: modifier }))];
}

/** The steps that type the text on a keyboard of the United States. */
export function TypingSteps(text: string): readonly InputStep[] {
    return Array.from(text).flatMap(sign => {
        const key = _shiftedSigns.get(sign) ?? sign.toLowerCase();
        return ChordSteps(key === sign ? [] : ["Shift"], key);
    });
}