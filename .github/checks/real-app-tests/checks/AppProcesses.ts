import { DotNetName } from "../driver/DotNetName.ts";
import type { RunningApp } from "../driver/RunningApp.ts";
import { LookFor } from "../driver/Waits.ts";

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

/** The numbers of the processes of the .NET program of the app, once it has any. */
export function DotNetProcessesOf(app: RunningApp): Promise<readonly number[]> {
    return ProcessesOf(app, new RegExp(DotNetName.replaceAll(".", "\\."), "u"));
}