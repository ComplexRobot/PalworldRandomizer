/** The choice of the user to turn a member of a group on or off alone. */
export interface IMemberChoice {
    /** The internal name of the setting of the group. */
    readonly Group: string;

    /** The key of the area or the symbol of the character. */
    readonly Name: string;

    /** Whether the member is then on. */
    readonly IsOn: boolean;
}