import type { TestApp } from "./TestApp.ts";
import { See } from "./Waiting.ts";

/** Presses Tab until the target has the focus. Fails when it takes more presses than the most. */
export async function TabTo(app: TestApp, target: () => HTMLElement | null, most: number): Promise<void> {
    for (let pressed = 0; pressed < most && document.activeElement !== target(); pressed++) {
        await app.Press("Tab");
    }

    await See(() => document.activeElement === target(), true);
}