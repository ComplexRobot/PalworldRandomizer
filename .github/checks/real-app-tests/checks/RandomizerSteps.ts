import type { App } from "../driver/App.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { PressInPage } from "./PageSteps.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The labels of settings of the randomizer. */
export const RandomizerLabels = { Seed: "Random Seed: Seed", Lock: "Random Seed: Lock Seed",
    Restore: "Auto-Restore Settings" } as const;

/** Opens the page with the settings of the randomizer, and waits until it shows the seed and whether it is locked. */
export async function OpenRandomizer(app: App, seed: string, isLocked: boolean): Promise<void> {
    await PressInPage(app, "button", "Pal Spawn Randomizer Settings");
    await PressInPage(app, "button", "Additional Settings");
    await app.Until("the seed and its lock", (labels: typeof RandomizerLabels, wanted: string, isOn: boolean) => {
        const [box, lock] = [probe.Labeled(labels.Seed), probe.Labeled(labels.Lock)];
        return box?.value === wanted && lock instanceof HTMLInputElement && lock.checked === isOn;
    }, RandomizerLabels, seed, isLocked);
}