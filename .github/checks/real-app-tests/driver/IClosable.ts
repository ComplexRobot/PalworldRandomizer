/** What PartRun needs of a machine, with a desktop app or with Safari. */
export interface IClosable {
    /** What the machine did beside its orders so that the checks could go on, for the summary. */
    readonly Notes: readonly string[];

    /** Ends the programs of the driver. */
    Close(): void;
}