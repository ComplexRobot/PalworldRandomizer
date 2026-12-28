/** The text that is selected in the box, or none for an input whose type has no selection. */
export function SelectedTextOf(textBox: HTMLInputElement): string {
    return textBox.value.slice(textBox.selectionStart ?? 0, textBox.selectionEnd ?? 0);
}