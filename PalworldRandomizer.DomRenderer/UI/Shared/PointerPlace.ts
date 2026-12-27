import type { userEvent } from "@testing-library/user-event";

/** A place of the pointer, as user-event takes it. */
export type PointerPlace = Exclude<Parameters<typeof userEvent.pointer>[0], string | readonly unknown[]>;