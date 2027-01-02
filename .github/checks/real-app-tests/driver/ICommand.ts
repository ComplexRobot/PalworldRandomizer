/** A program that the driver runs, with its arguments. */
export interface ICommand {
    /** The program. */
    readonly Program: string;

    /** What the program gets. */
    readonly Arguments: readonly string[];

    /** The variables of the program, by default those of the driver. */
    readonly Environment?: Readonly<NodeJS.ProcessEnv>;
}