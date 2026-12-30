import type { App } from "../driver/App.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import type { ISystem } from "../driver/ISystem.ts";
import { PressInPage } from "./PageSteps.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The labels of settings of the randomizer. */
export const RandomizerLabels = { Seed: "Random Seed: Seed", Lock: "Random Seed: Lock Seed",
    Restore: "Auto-Restore Settings" } as const;

/** The seed that LockSeed types. */
export const TypedSeed = "7654321";

/** Opens the page with the settings of the randomizer, and waits until it shows the seed and whether it is locked. */
export async function OpenRandomizer(app: App<ISystem>, seed: string, isLocked: boolean): Promise<void> {
    await PressInPage(app, "button", "Pal Spawn Randomizer Settings");
    await PressInPage(app, "button", "Additional Settings");
    await app.Until("the seed and its lock", (labels: typeof RandomizerLabels, wanted: string, isOn: boolean) => {
        const [box, lock] = [probe.Labeled(labels.Seed), probe.Labeled(labels.Lock)];
        return box?.value === wanted && lock instanceof HTMLInputElement && lock.checked === isOn;
    }, RandomizerLabels, seed, isLocked);
}

/** Locks the seed, and types another one with the keyboard. */
export async function LockSeed(app: App<ISystem>): Promise<void> {
    await app.ClickLabeled(RandomizerLabels.Lock);
    await app.ClickLabeled(RandomizerLabels.Seed);
    await app.Until("the seed with the keys", (label: string) => document.activeElement === probe.Labeled(label),
        RandomizerLabels.Seed);
    await app.Type(TypedSeed);
    await app.Keys("Enter");
}