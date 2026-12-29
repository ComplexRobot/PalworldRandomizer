from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from case_fakes.setting_kind import SettingKind
from cases.randomizer_cases import (ADDITIONAL_SETTINGS, AUTO_RESTORE, CAP_LEVEL, CUT_LEVEL, DRAGGED_LEVEL,
    FIRST_CAP_LEVEL, FIRST_LEVEL, FIRST_SCALE_MODE, LEAST_WEIGHT, LEVEL_ADJUSTMENT, LEVEL_CAP, OFF, ON, PROBABILITY,
    RANDOM_WEIGHTS, RARITY_WEIGHT, RARITY_WEIGHTS, SCALE_MODE, TYPED_LEVEL, WEIGHTS_BUTTON)


# A setting of the randomizer in the simulated app, or its long description, which has the name of its button while it
# is cut and is on while it shows whole: the category that shows it, its name, its kind, its value at a first start, how
# far its control lies below the top of the window, and the name of the switch or option that must be on, or None for
# one that is never disabled.
@dataclass(frozen=True)
class SimulatedSetting:
    category: str
    name: str
    kind: SettingKind
    value: str
    top: float
    needed: str | None = None


# The settings that the cases use, in the order in which the Tab key goes through each category. The last one lies below
# the window, so that a case has to scroll.
SETTINGS: Mapping[str, SimulatedSetting] = MappingProxyType({setting.name: setting for setting in (
    SimulatedSetting(LEVEL_ADJUSTMENT, CUT_LEVEL, SettingKind.DESCRIPTION, OFF, 60),
    SimulatedSetting(LEVEL_ADJUSTMENT, DRAGGED_LEVEL, SettingKind.NUMBER, FIRST_LEVEL, 100),
    SimulatedSetting(LEVEL_ADJUSTMENT, TYPED_LEVEL, SettingKind.NUMBER, FIRST_LEVEL, 140),
    SimulatedSetting(LEVEL_ADJUSTMENT, CAP_LEVEL, SettingKind.NUMBER, FIRST_CAP_LEVEL, 180, LEVEL_CAP),
    SimulatedSetting(LEVEL_ADJUSTMENT, LEVEL_CAP, SettingKind.SWITCH, OFF, 220),
    SimulatedSetting(LEVEL_ADJUSTMENT, SCALE_MODE, SettingKind.DROPDOWN, FIRST_SCALE_MODE, 260),
    SimulatedSetting(PROBABILITY, RANDOM_WEIGHTS, SettingKind.OPTION, OFF, 100),
    SimulatedSetting(PROBABILITY, WEIGHTS_BUTTON, SettingKind.DESCRIPTION, OFF, 260),
    SimulatedSetting(PROBABILITY, LEAST_WEIGHT, SettingKind.NUMBER, "10", 140, RANDOM_WEIGHTS),
    SimulatedSetting(PROBABILITY, RARITY_WEIGHTS, SettingKind.OPTION, ON, 180),
    SimulatedSetting(PROBABILITY, RARITY_WEIGHT, SettingKind.NUMBER, "60", 220, RARITY_WEIGHTS),
    SimulatedSetting(ADDITIONAL_SETTINGS, AUTO_RESTORE, SettingKind.SWITCH, ON, 700),
)})
