import { PhotinoExternal, Post, PostPageShown, PostPhase } from "./PhotinoExternal.ts";

const external = PhotinoExternal();
PostPhase(external, "PageOpened", 0);
await PostPageShown(external);
Post(external, "Shown");
Reflect.set(globalThis, "booted", true);
const script = document.createElement("script");
script.type = "module";
script.src = "host.js";
document.head.append(script);
