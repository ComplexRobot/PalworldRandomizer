import {
    Choice, Choices, Exactly, Flag, MessagePlace, ObjectOf, OneOf, ParseMessage, type KindChecks, type TaggedObject,
} from "./WireChecks.ts";
import { PointerButtons, ShellKeyModifiers, ShellKeys } from "./WireNames.ts";
import { WireVersion } from "./WireProtocol.ts";

/** The checks of the fields of each query by its tag, the same checks that presentation applies. */
const _queryChecks = {
    KeyPressed: { Key: Choice(ShellKeys), Modifiers: Choices(ShellKeyModifiers) },
    TextInput: {},
    PointerButtonPressed: { PointerButton: Choice(PointerButtons) },
} as const satisfies KindChecks;

/** The check of a query, which gives the query with only the fields of its kind. */
const _queryCheck = OneOf(_queryChecks);

/** The place of a query that is checked before it is sent, as the error of a failed check names it. */
const _queryPlace = "query";

/** The check of the decision that presentation returns for a query. */
const _decisionCheck = ObjectOf({ Kind: Exactly("Decision"), Version: Exactly(WireVersion), CancelsDefault: Flag });

/** A question about a browser event whose default action a renderer cancels or not, with its tag in the field Kind. */
export type Query = TaggedObject<typeof _queryChecks>;

/** The call of the host that hands presentation the text of a query message and returns the text of its decision. */
export type AskQuery = (message: string) => string;

/** The tags of the queries, each once. */
export const QueryKinds = Object.keys(_queryChecks) as readonly Query["Kind"][];

/** Whether to cancel the default action of the query's event, as presentation decides it in the call that returns. */
export function CancelsDefault(query: Query, ask: AskQuery): boolean {
    const checked = _queryCheck(query, _queryPlace);
    const decision = ask(JSON.stringify({ Kind: "Query", Version: WireVersion, Query: checked }));
    return _decisionCheck(ParseMessage(decision), MessagePlace).CancelsDefault;
}