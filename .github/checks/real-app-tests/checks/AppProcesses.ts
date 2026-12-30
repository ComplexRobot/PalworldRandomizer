import type { RunningApp } from "../driver/RunningApp.ts";
import { LookFor } from "../driver/Waits.ts";

/** The process of the .NET program. */
export const DotNetProgram = /PalworldRandomizer\.AppProcess/u;

/** The numbers of the processes of the app whose names match, once it has any. */
export function ProcessesOf(app: RunningApp, name: RegExp): Promise<readonly number[]> {
    let names = "";
    return LookFor(`a process ${String(name)}`, async () => {
        const family = await app.Family();
        names = family.map(process => process.Name).join(", ");
        const found = family.filter(process => name.test(process.Name)).map(process => process.Id);
        return found.length > 0 && found;
    }, () => `It has ${names}.`);
}