/** Holds back the database of the icons, for which .NET waits during a loading. */
export interface IIconGate {
    /** Whether .NET waits for the database. */
    IsHeld: boolean;

    /** Gives .NET the database. */
    readonly Open: () => void;
}