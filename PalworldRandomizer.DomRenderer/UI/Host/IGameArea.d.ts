/** An area of the loaded game that the randomizer can change. */
export interface IGameArea {
    /** The key by which .NET knows the area. */
    readonly Key: string;

    /** The short name that the app shows. */
    readonly Name: string;

    /** The internal name of the setting whose switch decides about the area, such as RandomizeField. */
    readonly Group: string;
}