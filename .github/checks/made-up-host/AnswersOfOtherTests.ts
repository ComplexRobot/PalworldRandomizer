import { DesktopSystems, type MadeUpSystem } from "./MadeUpSystem.ts";

/** A kind of answer that no question can bring about. */
interface IOtherAnswer {
    /** The kind, as the guard names it. */
    readonly Kind: string;

    /** The systems that have it. */
    readonly Systems: readonly MadeUpSystem[];

    /** The test that brings it about with a real host. Whoever replaces that test names the new one here. */
    readonly Test: string;
}

/**
 * The kinds of answers of the made-up host that no question can bring about, because only the hand of a user chooses a
 * file in a dialog of the system, and only then Chromium hands the page one that it can remember.
 */
export const AnswersOfOtherTests: readonly IOtherAnswer[] = [
    {
        Kind: "GameFiles.Choose gives a file", Systems: DesktopSystems,
        Test: "platform-tests/live_game_files.py: test_the_dialog_chooses_each_file",
    },
    {
        Kind: "GameFiles.Choose gives null", Systems: DesktopSystems,
        Test: "platform-tests/live_game_files.py: test_a_dialog_can_stay_open_and_be_canceled",
    },
    {
        Kind: "GameFiles.Choose gives a file", Systems: ["Chromium"],
        Test: "platform-tests/browsers/file_checks.py: check_remembered_files",
    },
];