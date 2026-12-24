import type { StoreApi } from "zustand/vanilla";

/** A state that components follow and only the commands that hold it change. */
export type FollowedState<State> = Pick<StoreApi<State>, "getState" | "getInitialState" | "subscribe">;