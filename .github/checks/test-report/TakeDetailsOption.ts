/** The option that has the tests look at their small details too. */
const _option = "--details";

/** Takes the option from the front of the arguments of a runner. Gives whether it stands there, and the others. */
export function TakeDetailsOption(values: readonly string[]):
readonly [hasDetails: boolean, others: readonly string[]] {
    return values[0] === _option ? [true, values.slice(1)] : [false, values];
}