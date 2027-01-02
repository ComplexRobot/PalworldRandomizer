import type { ITest } from "../page/ITest.ts";
import { BorderTests } from "./BorderTests.ts";
import { CategoryTests } from "./CategoryTests.ts";
import { DockingTests } from "./DockingTests.ts";
import { HistoryTests } from "./HistoryTests.ts";
import { LanguageTests } from "./LanguageTests.ts";
import { MemberTests } from "./MemberTests.ts";
import { MenuTests } from "./MenuTests.ts";
import { PageTests } from "./PageTests.ts";
import { PanelTests } from "./PanelTests.ts";
import { PhoneTests } from "./PhoneTests.ts";
import { RandomizerTests } from "./RandomizerTests.ts";
import { ReaderTests } from "./ReaderTests.ts";
import { ScrolledWindowTests } from "./ScrolledWindowTests.ts";
import { SetupTests } from "./SetupTests.ts";
import { StripTests } from "./StripTests.ts";
import { TabDragTests } from "./TabDragTests.ts";
import { TabKeyTests } from "./TabKeyTests.ts";
import { TextSizeTests } from "./TextSizeTests.ts";
import { ToastTests } from "./ToastTests.ts";

/** The tests of the interface. The files with the longest tests come first, so that none of them ends the run. */
export const Tests: readonly ITest[] = [
    ...MemberTests, ...CategoryTests, ...ScrolledWindowTests, ...StripTests, ...TabKeyTests, ...TabDragTests,
    ...MenuTests, ...DockingTests, ...PanelTests, ...BorderTests, ...PageTests, ...RandomizerTests, ...LanguageTests,
    ...TextSizeTests, ...ToastTests, ...HistoryTests, ...SetupTests, ...PhoneTests, ...ReaderTests,
];