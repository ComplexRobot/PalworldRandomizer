import type { InputStep } from "./InputStep.ts";

/** The keys of signs that a keyboard of the United States types only with Shift. */
const _shiftedSigns: ReadonlyMap<string, string> = new Map([["_", "-"], [":", ";"], ["~", "`"], ["+", "="],
    ["|", "\\"], ["\"", "'"]]);

/** The other signs that need Shift there. On Windows, the codes of some of them belong to other keys. */
const _unknownSigns = "!@#$%^&*(){}<>?";

/** The steps that press the key while the modifiers are down. */
export function ChordSteps(modifiers: readonly string[], key: string): readonly InputStep[] {
    return [...modifiers.map(modifier => ({ Press: modifier })), { Press: key }, { Release: key },
        ...modifiers.toReversed().map(modifier => ({ Release: modifier }))];
}

/**
 * The steps that type the text on a keyboard of the United States. Fails for a sign that needs Shift there and whose
 * key is not known here.
 */
export function TypingSteps(text: string): readonly InputStep[] {
    return Array.from(text).flatMap(sign => {
        if (_unknownSigns.includes(sign)) {
            throw new Error(`The driver does not know the key of the sign ${sign} in ${text}.`);
        }

        const key = _shiftedSigns.get(sign) ?? sign.toLowerCase();
        return ChordSteps(key === sign ? [] : ["Shift"], key);
    });
}