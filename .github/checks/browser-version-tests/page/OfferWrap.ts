/** Gives the other changes of the page Wrap, which has them take the calls of a method of the browser. */
export function OfferWrap(): void {
    window.Wrap = (owner, name, act) => {
        const method = owner[name];
        owner[name] = function (this: unknown, ...given) {
            return act((...values) => Reflect.apply(method, this, values), given, this);
        };
    };
}