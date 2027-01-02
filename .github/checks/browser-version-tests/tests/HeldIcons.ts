import type { Visit } from "../driver/Visit.ts";

/** Waits until a loading of .NET waits for the database of the icons, which HoldIcons holds back. */
export async function WaitsForIcons(visit: Visit): Promise<void> {
    await visit.Shows("a loading that waits for the database", () => window.IconGate.IsHeld, true);
}

/** Gives .NET the database of the icons. */
export async function ReleaseIcons(visit: Visit): Promise<void> {
    await visit.Page.evaluate(() => {
        window.IconGate.Open();
    });
}