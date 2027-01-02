import { DotNetName } from "../driver/DotNetName.ts";
import type { IProcess } from "../driver/IProcess.ts";
import { Limits } from "../driver/Limits.ts";
import type { RunningApp } from "../driver/RunningApp.ts";
import { LookFor } from "../driver/Waits.ts";

/** The name of the .NET program of the app within the name of its process. */
function DotNetProgram(): RegExp {
    return new RegExp(DotNetName.replaceAll(".", "\\."), "u");
}

/** The numbers of those of the processes whose names match. */
function NumbersOf(processes: readonly IProcess[], name: RegExp): readonly number[] {
    return processes.filter(process => name.test(process.Name)).map(process => process.Id);
}

/** The numbers of the processes of the app whose names match, once it has any. */
export function ProcessesOf(app: RunningApp, name: RegExp, limit: number = Limits.Step): Promise<readonly number[]> {
    let names = "";
    return LookFor(`a process ${String(name)}`, async () => {
        const family = await app.Family();
        names = family.map(process => process.Name).join(", ");
        const found = NumbersOf(family, name);
        return found.length > 0 && found;
    }, () => `It has ${names}.`, limit);
}

/** The numbers of the processes of the .NET program of the app, once it has any. */
export function DotNetProcessesOf(app: RunningApp, limit: number = Limits.Step): Promise<readonly number[]> {
    return ProcessesOf(app, DotNetProgram(), limit);
}

/** The numbers of the processes of the .NET program that the app has now. */
export async function PresentDotNetProcessesOf(app: RunningApp): Promise<readonly number[]> {
    return NumbersOf(await app.Family(), DotNetProgram());
}