/** A listener outside of the elements of the app. */
interface IListener {
    /** What it listens to. */
    readonly Target: EventTarget;

    /** The name of the event. */
    readonly Name: string;

    /** The listener. */
    readonly Take: EventListenerOrEventListenerObject | null;

    /** How it listens. */
    readonly Options: boolean | AddEventListenerOptions | undefined;
}

/** Notes the listeners that the app adds to the page itself, so that the next start of the app finds none of them. */
export class ListenerNotes {
    /** The listeners since the last call of Remove. */
    private readonly _listeners: IListener[] = [];

    /** Notes each listener on the target from now on. */
    Watch(target: EventTarget): void {
        const add = target.addEventListener.bind(target);
        target.addEventListener = (name: string, take: EventListenerOrEventListenerObject | null,
            options?: boolean | AddEventListenerOptions) => {
            this._listeners.push({ Target: target, Name: name, Take: take, Options: options });
            add(name, take, options);
        };
    }

    /** Takes each noted listener away. */
    Remove(): void {
        this._listeners.splice(0).forEach(({ Target: target, Name: name, Take: take, Options: options }) => {
            target.removeEventListener(name, take, options);
        });
    }
}