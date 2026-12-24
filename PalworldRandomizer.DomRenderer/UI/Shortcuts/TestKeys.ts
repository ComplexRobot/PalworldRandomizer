import type { KeyPress } from "./KeyPress.ts";

/** The press of the key with the modifier keys that are held. */
export function PressOf(key: string, code: string, held: Partial<KeyPress> = {}): KeyPress {
    return { key, code, ctrlKey: false, shiftKey: false, altKey: false, metaKey: false, ...held };
}