import type { AppData } from "./AppData.ts";
import { DesktopStart } from "./DesktopStart.ts";
import type { IHostDriver } from "./IHostDriver.ts";
import type { IStartOutcome } from "./IStartOutcome.ts";
import type { QuestionFiles } from "./QuestionFiles.ts";
import type { Situation } from "./Situation.ts";

/** Starts the desktop app of this computer. */
export class DesktopDriver implements IHostDriver {
    /** The files of the questions. */
    private readonly _files: QuestionFiles;

    /** The data folder of the app. */
    private readonly _data: AppData;

    /** Takes the files of the questions and the data folder of the app. */
    public constructor(files: QuestionFiles, data: AppData) {
        this._files = files;
        this._data = data;
    }

    /** Starts the app in the situation, and settles once it has ended. */
    public Ask(situation: Situation): Promise<IStartOutcome> {
        return new DesktopStart(this._files, this._data, situation).Run();
    }

    /** Leaves nothing of the questions in the data folder. */
    public End(): void {
        this._data.End();
    }
}