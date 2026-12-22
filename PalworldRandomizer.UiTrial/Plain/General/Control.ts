import { spreadProps, VanillaMachine } from "@zag-js/vanilla";
import type { Scope } from "./Scope.ts";

/** The attributes and handlers that Zag gives an element. */
type Attributes = Readonly<Record<string, unknown>>;

/** The machine that the vanilla package of Zag runs. */
type Machine = ConstructorParameters<typeof VanillaMachine>[0];

/** The service of a running machine. */
type Service = VanillaMachine<never>["service"];

let _nextId = 0;

/** A new id for a control. */
export function NextId(): string {
    _nextId += 1;
    return `control-${String(_nextId)}`;
}

/** Runs a machine of Zag and writes its attributes to elements each time that its state changes. */
export class Control<Api> {
    /** The running machine. */
    private readonly _machine: VanillaMachine<never>;

    /** Reads the state of the machine as the calls of the control. */
    private readonly _connect: (service: Service) => Api;

    /** The elements, each with the attributes it takes from the state. */
    private readonly _parts: (readonly [Element, (api: Api) => Attributes])[] = [];

    /** The calls after each change. */
    private readonly _changed: ((api: Api) => void)[] = [];

    /** Prepares the machine with its settings until the scope closes. */
    public constructor(scope: Scope, machine: unknown, settings: object, connect: (service: never) => Api) {
        this._machine = new VanillaMachine(machine as Machine, settings) as unknown as VanillaMachine<never>;
        this._connect = connect as (service: Service) => Api;
        scope.Add(this._machine.subscribe(() => {
            this.Draw();
        }));
        scope.Add(() => {
            this._machine.stop();
        });
    }

    /** The calls of the control in its present state. */
    public get Api(): Api {
        return this._connect(this._machine.service);
    }

    /** Gives the element the attributes and returns it. */
    public Part<Part extends Element>(element: Part, attributes: (api: Api) => object): Part {
        this._parts.push([element, attributes as (api: Api) => Attributes]);
        return element;
    }

    /** Calls the function after each change. */
    public OnChange(changed: (api: Api) => void): void {
        this._changed.push(changed);
    }

    /** Changes settings of the machine. */
    public Set(settings: object): void {
        this._machine.updateProps(settings as never);
    }

    /** Draws the control and starts the machine, once its elements are in the page. */
    public Start(): void {
        this.Draw();
        this._machine.start();
    }

    /** Writes the state to the elements. */
    public Draw(): void {
        const api = this.Api;

        for (const [element, attributes] of this._parts) {
            spreadProps(element, attributes(api));
        }

        for (const changed of this._changed) {
            changed(api);
        }
    }
}
