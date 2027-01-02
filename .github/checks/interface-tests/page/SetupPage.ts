import { Button, Named, Need, Page, Shown, ShownAs } from "./Looks.ts";
import { ByScript, type Press } from "./Press.ts";
import type { TestApp } from "./TestApp.ts";
import { Words } from "./Texts.ts";

/** Opens the page with Setup. */
export async function OpenSetup(app: TestApp, press = ByScript(app)): Promise<void> {
    await app.Step("Setup", () => press(Button("SettingsPageName")), [() => Shown(".setup", Page()).length, 1]);
}

/** A look for the control with the label. */
export function Labeled(name: string): () => HTMLSelectElement | HTMLTextAreaElement | null {
    return () => {
        const control = Named(Words(name), "select, textarea")();
        return control instanceof HTMLSelectElement || control instanceof HTMLTextAreaElement ? control : null;
    };
}

/** The box of the game file. */
export function FileBox(name: string): HTMLElement {
    return Need(`[data-game-file=${name}]`, Page());
}

/** The text boxes of the dates that hide a part of their text. */
export function CutBoxes(): string {
    return ShownAs(HTMLTextAreaElement, ".dates textarea", Page()).filter(box =>
        box.scrollWidth > box.clientWidth + 1 || box.scrollHeight > box.clientHeight + 1).map(box => box.value).join();
}

/** Types the date format in the place of the present one. */
export async function TypeFormat(app: TestApp, press: Press, format: string): Promise<void> {
    await press(Labeled("FileDateFormatName"));
    const box = Labeled("FileDateFormatName")();

    if (box instanceof HTMLTextAreaElement) {
        box.select();
    }

    await app.Type(format);
    await app.Press("Enter");
}

/** Types a date format that is not good. */
export async function TypeBadFormat(app: TestApp, press: Press): Promise<void> {
    await app.Step("a bad date format", () => TypeFormat(app, press, "HH:mm"),
        [() => Shown(".dates .warning-button", Page()).length, 1]);
    await app.Detail("the boxes of the dates show their whole texts", null, [CutBoxes, ""]);
}