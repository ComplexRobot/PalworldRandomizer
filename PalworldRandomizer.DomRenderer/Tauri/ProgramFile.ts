import { invoke } from "@tauri-apps/api/core";
import type { IProgramFile } from "./IProgramFile.js";

/** The file of the app's program in the app's data folder, which the host writes and removes. */
export class ProgramFile implements IProgramFile {
    /** Has the host write the file when it is missing, and name the files of other versions. */
    public Provide(): Promise<readonly string[]> {
        return invoke("ProvideProgram");
    }

    /** Has the host remove the file, or log why it cannot. */
    public Remove(): Promise<void> {
        return invoke("RemoveProgram");
    }
}