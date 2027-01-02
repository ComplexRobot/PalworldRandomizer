import type { MadeUpHost } from "../../made-up-host/MadeUpHost.ts";
import { IsDesktop, type MadeUpSystem } from "../../made-up-host/MadeUpSystem.ts";
import { CanDo, type Deed } from "../Deed.ts";
import { PointerPlace } from "../PointerPlace.ts";
import type { IHand } from "./IHand.ts";
import { PalIcon } from "./QuestionGame.ts";
import { QuestionFolder } from "./QuestionHost.ts";

/** Does the deeds around the made-up host. */
export class MadeUpHand implements IHand {
    /** The start of the path of each file. */
    public readonly Folder: string;

    /** Where the host pretends to run. */
    private readonly _system: MadeUpSystem;

    /** The host. */
    private readonly _host: MadeUpHost;

    /** Takes the host and where it pretends to run. */
    public constructor(system: MadeUpSystem, host: MadeUpHost) {
        this.Folder = IsDesktop(system) ? QuestionFolder : "";
        this._system = system;
        this._host = host;
    }

    /** Does the deed, if that is possible on the system. */
    public Do(deed: Deed): Promise<boolean> {
        const canDo = CanDo(this._system, deed);

        if (canDo) {
            this.DoPossible(deed);
        }

        return Promise.resolve(canDo);
    }

    /** The texts in the error log. */
    public ReadLog(): Promise<readonly string[]> {
        return Promise.resolve([...this._host.Errors]);
    }

    /** Does the deed. */
    private DoPossible(deed: Deed): void {
        const {
            DotNet: dotNet, Dialogs: dialogs, Disk: disk, Drags: drags, Icons: icons, Storage: storage,
        } = this._host;

        switch (deed.Kind) {
            case "SetAccess":
                storage.SetAccess(deed.File, deed.Access);
                break;
            case "Replace":
                disk.Put(`${QuestionFolder}${deed.File}`, { Kind: "Other" });
                break;
            case "Remove":
                disk.Remove(`${QuestionFolder}${deed.File}`);
                break;
            case "Drag":
                drags.Move(PointerPlace);
                break;
            case "Drop":
                drags.Move(PointerPlace);
                drags.Drop(PointerPlace, deed.Files.map(name => `${QuestionFolder}${name}`));
                break;
            case "Leave":
                drags.Leave();
                break;
            case "PickDropped":
            case "PlanDialog":
                dialogs.Plan(deed.File === null ? null : `${QuestionFolder}${deed.File}`);
                break;
            case "LockIcon":
                icons.Lock(PalIcon(this._system));
                break;
            case "EndDotNet":
                dotNet.End();
                break;
        }
    }
}