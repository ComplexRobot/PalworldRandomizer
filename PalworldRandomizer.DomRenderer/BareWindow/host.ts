import { PhotinoExternal, PostPageShown, PostPhase } from "../Photino/PhotinoExternal.ts";

const _external = PhotinoExternal();
PostPhase(_external, "PageOpened", 0);
await PostPageShown(_external);