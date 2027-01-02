import type { MadeUpSystem } from "./MadeUpSystem.ts";

/** A kind of answer that no question can bring about. */
interface IOtherAnswer {
    /** The kind, as the guard names it. */
    readonly Kind: string;

    /** The systems that have it. */
    readonly Systems: readonly MadeUpSystem[];

    /** The test that brings it about with a real host. Whoever replaces that test names the new one here. */
    readonly Test: string;
}

/** The check that chooses files in the dialogs of Windows and Linux, and cancels one. */
const _dialogCheck = "real-app-tests/checks/FileChecks.ts: A new user chooses both files in the dialogs of the system";

/** The check that does the same in the dialog of macOS. */
const _macDialogCheck = "real-app-tests/mac/MacChecks.ts: A new user chooses both files in the dialog of macOS";

/**
 * The kinds of answers of the made-up host that no question can bring about, because only the hand of a user chooses a
 * file in a dialog of the system, and only then Chromium hands the page one that it can remember.
 */
export const AnswersOfOtherTests: readonly IOtherAnswer[] = [
    { Kind: "GameFiles.Choose gives a file", Systems: ["Windows", "Linux"], Test: _dialogCheck },
    { Kind: "GameFiles.Choose gives null", Systems: ["Windows", "Linux"], Test: _dialogCheck },
    { Kind: "GameFiles.Choose gives a file", Systems: ["Mac"], Test: _macDialogCheck },
    { Kind: "GameFiles.Choose gives null", Systems: ["Mac"], Test: _macDialogCheck },
    {
        Kind: "GameFiles.Choose gives a file", Systems: ["Chromium"],
        Test: "platform-tests/browsers/file_checks.py: check_remembered_files",
    },
];