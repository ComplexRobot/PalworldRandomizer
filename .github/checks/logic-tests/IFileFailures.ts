/** Why the TypeScript tests failed, by the names of the tests and the files. Null stands for one that passed. */
export interface IFileFailures {
    /** The tests, each by its file and its name. Tests of one name count as one, which fails when any of them does. */
    readonly Tests: ReadonlyMap<string, string | null>;

    /** The files, which can fail beside their tests, such as by a crash or an error after the last test. */
    readonly Files: ReadonlyMap<string, string | null>;
}