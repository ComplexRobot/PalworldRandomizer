import type { App } from "./App.ts";
import type { IPageProbe } from "./IPageProbe.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The labels of the settings of the randomizer that the checks change. */
export const RandomizerLabels = { Seed: "Random Seed: Seed", Lock: "Random Seed: Lock Seed",
    Restore: "Auto-Restore Settings" } as const;

/** Opens the settings of the randomizer from the New Tab page, and waits until the seed shows with its lock. */
export async function OpenRandomizer(app: App, seed: string, isLocked: boolean): Promise<void> {
    await app.Click("button", "Pal Spawn Randomizer Settings");
    await app.Click("button", "Additional Settings");
    await WaitForSeed(app, seed, isLocked);
}

/** Waits until the seed shows with its lock on or off. */
export async function WaitForSeed(app: App, seed: string, isLocked: boolean): Promise<void> {
    await app.Until("the seed with its lock", (labels, value, isOn) => {
        const [box, lock] = [labels.Seed, labels.Lock].map(label => probe.Labeled(label));
        return box?.value === value && lock instanceof HTMLInputElement && lock.checked === isOn;
    }, RandomizerLabels, seed, isLocked);
}