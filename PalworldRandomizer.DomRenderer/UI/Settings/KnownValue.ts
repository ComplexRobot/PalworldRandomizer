/** Tells whether the app knows the saved value of a setting. */
export type KnownValue<Value> = (value: unknown) => value is Value;