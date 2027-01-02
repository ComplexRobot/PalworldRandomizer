/** Whether both describe the same property. */
function IsSame(first: PropertyDescriptor | undefined, second: PropertyDescriptor | undefined): boolean {
    return first?.value === second?.value && first?.get === second?.get && first?.set === second?.set
        && first?.writable === second?.writable;
}

/** The own properties that objects have at first. Tests change them, and the next test file needs them as they were. */
export class KeptState {
    /** The properties of each object. */
    private readonly _properties: readonly (readonly [object, ReadonlyMap<PropertyKey, PropertyDescriptor>])[];

    /** Notes the properties of the objects. */
    public constructor(objects: readonly object[]) {
        this._properties = objects.map(owner => [owner, new Map(Reflect.ownKeys(owner).map(name =>
            [name, Object.getOwnPropertyDescriptor(owner, name) ?? {}]))] as const);
    }

    /** Gives the objects back what they had at first. Throws an error for a property that a test made final. */
    public Restore(): void {
        this._properties.forEach(([owner, properties]) => {
            new Set([...Reflect.ownKeys(owner), ...properties.keys()]).forEach(name => {
                const before = properties.get(name);
                const present = Object.getOwnPropertyDescriptor(owner, name);
                // Node.js keeps objects of its own under symbols, which it defines for good at their first use.
                const isOfNode = typeof name === "symbol" && present?.configurable === false;

                if (isOfNode || IsSame(present, before)) {
                    return;
                }

                const isRestored = before === undefined
                    ? Reflect.deleteProperty(owner, name) : Reflect.defineProperty(owner, name, before);

                if (!isRestored) {
                    throw new Error(`A test defined ${String(name)} for good. Define it as configurable.`);
                }
            });
        });
    }
}