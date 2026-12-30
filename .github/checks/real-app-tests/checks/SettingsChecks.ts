// The files lie on a real disk, which the app writes until its process ends or is killed. A test of the logic keeps
// them in memory, so it cannot show what a new process finds.
import Assert from "node:assert/strict";
import { mkdirSync, renameSync, rmdirSync } from "node:fs";
import Path from "node:path";
import { DiskName } from "../../../../PalworldRandomizer.DomRenderer/UI/GameFiles/GameFileNames.ts";
import { RandomizerSettingsName } from "../../../../PalworldRandomizer.DomRenderer/UI/Randomizer/RandomizerFiles.ts";
import { SettingsName } from "../../../../PalworldRandomizer.DomRenderer/UI/Settings/SettingsName.ts";
import type { App } from "../driver/App.ts";
import type { ICheck } from "../driver/ICheck.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import type { UserData } from "../driver/UserData.ts";
import { LookFor } from "../driver/Waits.ts";
import { OpenSetup, OpenTab, PressInPage, WaitForToast } from "./PageSteps.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The names of the settings files. */
const _files = { Setup: SettingsName, Randomizer: RandomizerSettingsName } as const;

/** The labels of settings of the randomizer. */
const _labels = { Seed: "Random Seed: Seed", Lock: "Random Seed: Lock Seed",
    Restore: "Auto-Restore Settings" } as const;

/** The seed that the user types. */
const _seed = "7654321";

/** The example of a date in the chosen form. */
const _example = "31-12-2026 17:08";

/** The values in the settings file of the randomizer. */
function RandomizerValues(user: UserData): unknown {
    const { AutoRestore: restores, Values: values } = user.Settings(_files.Randomizer);
    const [seed, isLocked] = values instanceof Object
        ? [Reflect.get(values, "RandomSeed"), Reflect.get(values, "RandomSeedLocked")] : [];
    return [restores, seed, isLocked];
}

/** Waits until the settings file of the randomizer holds the values. */
async function WaitForValues(user: UserData, ...values: readonly unknown[]): Promise<void> {
    await LookFor(`the values ${JSON.stringify(values)} on the disk`, () =>
        JSON.stringify(RandomizerValues(user)) === JSON.stringify(values), () =>
        `The file has ${JSON.stringify(RandomizerValues(user))}.`);
}

/** Opens the page with the settings of the randomizer, and waits until it shows the seed and whether it is locked. */
async function OpenRandomizer(app: App, seed: string, isLocked: boolean): Promise<void> {
    await PressInPage(app, "button", "Pal Spawn Randomizer Settings");
    await PressInPage(app, "button", "Additional Settings");
    await app.Until("the seed and its lock", (labels: typeof _labels, wanted: string, isOn: boolean) => {
        const [box, lock] = [probe.Labeled(labels.Seed), probe.Labeled(labels.Lock)];
        return box?.value === wanted && lock instanceof HTMLInputElement && lock.checked === isOn;
    }, _labels, seed, isLocked);
}

/** Clicks the switch of the label without input of the system. */
async function PressSwitch(app: App, label: string): Promise<void> {
    await app.Until(`the switch ${label}`, (called: string) => {
        const found = probe.Labeled(called);
        found?.click();
        return found !== undefined;
    }, label);
}

/** Opens the list of the label, which the system draws, and chooses the entry by its first letter. */
async function Choose(app: App, label: string, choice: string): Promise<void> {
    await app.Input({ Move: await app.LabeledSpot(label) }, { Down: 1 }, { Up: 1 });
    await app.Window(`the open list of ${label}`, state => state.PopUpCount > 0);
    await app.Keys(choice.slice(0, 1).toLowerCase(), "Enter");
    await app.Until(`${choice} in the list`, (called: string, wanted: string) => {
        const list = probe.Labeled(called);
        return list instanceof HTMLSelectElement && list.selectedOptions[0]?.textContent === wanted;
    }, label, choice);
    await app.Window("the closed list", state => state.PopUpCount === 0);
}

/** The checks of what the app keeps for its next start. */
export const SettingsChecks: readonly ICheck[] = [
    {
        Name: "The next start has the settings of the user, also after the app was killed",
        Kind: "Input",

        /** Changes settings of the randomizer and the form of dates, and starts the app again. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const running = await stage.Launch(user);
            const app = await stage.Use(running);
            await OpenRandomizer(app, "0", false);
            await app.ClickLabeled(_labels.Lock);
            await app.ClickLabeled(_labels.Seed);
            await app.Until("the number with the keys", (label: string) =>
                document.activeElement === probe.Labeled(label), _labels.Seed);
            await app.Type(_seed);
            await app.Keys("Enter");
            await WaitForValues(user, true, Number(_seed), true);
            await OpenSetup(app);
            await Choose(app, "Order of day, month and year", "Day, month, year");
            await Choose(app, "Separator in dates", "Hyphen (-)");
            await Choose(app, "Clock", "24 hours");
            await LookFor("the form of dates on the disk", () => {
                const { DateOrder: order, DateSeparator: separator, Clock: clock } = user.Settings(_files.Setup);
                return [order, separator, clock].join() === "DayMonthYear,Hyphen,TwentyFourHours";
            });
            running.Kill();
            await running.End();
            const next = await stage.Start(user);
            await OpenSetup(next);
            await next.Until("the form of dates", (wanted: string) =>
                probe.Labeled("Example")?.value === wanted, _example);
            await OpenTab(next);
            await OpenRandomizer(next, _seed, true);
            await next.ClickLabeled(_labels.Restore);
            await LookFor("the switch on the disk", () => user.Settings(_files.Randomizer).AutoRestore === false);
        },
    },
    {
        Name: "Without Auto-Restore, a start has the first settings of the randomizer again",
        Kind: "Apart",

        /** Starts with the file that an app without the switch left. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            user.KeepSettings(_files.Randomizer, { AutoRestore: false,
                Values: { RandomSeed: Number(_seed), RandomSeedLocked: true }, ChangedMembers: {} });
            const app = await stage.Start(user);
            await OpenRandomizer(app, "0", false);
        },
    },
    {
        Name: "A setting that the disk refuses shows a message, and the next save has it",
        Kind: "Apart",
        LoggedErrors: [_files.Randomizer],

        /** Puts a folder in the place of the file. */
        async Run(stage) {
            const user = stage.NewUserWithFiles();
            const app = await stage.Start(user);
            const file = Path.join(user.AppFolder, "Config", _files.Randomizer);
            await OpenRandomizer(app, "0", false);
            await PressSwitch(app, _labels.Lock);
            await WaitForValues(user, true, 0, true);
            renameSync(file, `${file}.aside`);
            mkdirSync(file);
            await PressSwitch(app, _labels.Lock);
            await WaitForToast(app, "Settings could not be saved");
            await LookFor("the error in the error log", () => user.ErrorLog.includes(_files.Randomizer));
            rmdirSync(file);
            renameSync(`${file}.aside`, file);
            await PressSwitch(app, _labels.Restore);
            await WaitForValues(user, false, 0, false);
            await app.Until("no message", () => probe.Toasts().length === 0);
        },
    },
    {
        Name: "Damaged settings show a message, and the app leaves the file as it is",
        Kind: "Apart",
        LoggedErrors: [`${_files.Setup} could not be read.`],

        /** Starts with a file that holds no settings. */
        async Run(stage) {
            const user = stage.NewUser();
            user.KeepSettings(_files.Setup, "{");
            const app = await stage.Start(user);
            await WaitForToast(app, "Settings could not be read");
            await WaitForToast(app, `${DiskName("Archive")} is missing`);
            await LookFor("the error in the error log", () =>
                user.ErrorLog.includes(`${_files.Setup} could not be read.`));
            Assert.equal(user.RawSettings(_files.Setup), "{", "the damaged file");
        },
    },
];