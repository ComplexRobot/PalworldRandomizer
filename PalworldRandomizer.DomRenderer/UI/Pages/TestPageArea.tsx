import Assert from "node:assert/strict";
import type { ReactNode } from "react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { TabCommands } from "../Tabs/TabCommands.ts";
import type { Texts } from "../Texts/Texts.ts";
import { PageArea } from "./PageArea.tsx";
import { NewServices } from "./TestServices.ts";

/** The page area with the tabs, the texts and what the pages act on, which fails the test on an error. */
export function TestPageArea(tabs: TabCommands, texts: Texts = EnglishTexts, services = NewServices()): ReactNode {
    return <PageArea Tabs={tabs} Services={services} Texts={texts} ErrorLog={{ ReportError: Assert.fail }} />;
}