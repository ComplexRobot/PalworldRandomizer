# Usage: python trial.py <target> <version> <pages folder> <output folder> [fault]
# Runs the checks of the UI trial on one version of the page in the Photino window or a browser, with real input, and
# writes results.json, screenshots and the accessibility tree to the output folder. Fails when a check fails.
import json
import sys
import traceback
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "platform-tests")]

import systems
from driver.clock import Clock
from driver.key import Key
from trial_page import HOST, Failed, TrialPage

STRIP_WIDTH = 50
EDGE_TOLERANCE = 60
EDGE_INSET = 4
FRAME_LIMIT = 400
# The number of rows in the tree with every category open is 441, of which 180 areas are open at the start.
SIDES = ("left", "right", "top", "bottom")


# The middle of the place.
def middle(place):
    return place[0] + place[2] / 2, place[1] + place[3] / 2


# The part of the page inside the strips at its sides: left, top, right and bottom.
def inner(state):
    left, top, width, height = state["dock"]
    right, bottom = left + width, top + height

    for place in state["tabs"].values():
        if place and place[2] < STRIP_WIDTH < place[3]:
            if place[0] < left + STRIP_WIDTH:
                left = max(left, place[0] + place[2])
            elif place[0] + place[2] > right - STRIP_WIDTH:
                right = min(right, place[0])

    return left, top, right, bottom


# Whether the panel lies at the side of the page over its whole length.
def at_side(state, panel, side):
    place = state["panels"][panel]

    if place is None:
        return False

    left, top, right, bottom = inner(state)
    near = {"left": place[0] - left, "top": place[1] - top, "right": right - place[0] - place[2],
        "bottom": bottom - place[1] - place[3]}[side]
    whole = place[3] > (bottom - top) * 0.85 if side in ("left", "right") else place[2] > (right - left) * 0.9
    small = place[2] < (right - left) * 0.8 if side in ("left", "right") else place[3] < (bottom - top) * 0.8
    return abs(near) < EDGE_TOLERANCE and whole and small


# Whether the panel is hidden in a strip at the side: not shown, with an upright tab.
def in_strip(state, panel):
    tab = state["tabs"][panel]
    return state["panels"][panel] is None and tab is not None and tab[2] < STRIP_WIDTH < tab[3]


# The checks of one version on one target.
class Trial:
    def __init__(self, target, version, folder, output, fault):
        self.arguments = (target, folder, version)
        self.output = Path(output) / f"{target}-{version}{'-' + fault if fault else ''}"
        self.output.mkdir(parents=True, exist_ok=True)
        self.fault = f"&fault={fault}" if fault else ""
        self.clock = Clock()
        self.device = systems.input_device(self.clock)
        self.results = {}
        self.page = None

    # Runs the check, and keeps its result and a screenshot under its name.
    def check(self, name, run):
        try:
            detail = run()
            self.results[name] = {"ok": True, "detail": detail}
        except Exception as error:
            text = str(error) if isinstance(error, Failed) else traceback.format_exc()
            self.results[name] = {"ok": False, "detail": text}

            try:
                self.results[name]["state"] = self.page.state()
            except Exception:
                pass

            self.picture(f"failed-{name}")

        print(("ok      " if self.results[name]["ok"] else "FAILED  ") + name + ": "
            + str(self.results[name]["detail"]).strip(), flush=True)
        (self.output / "results.json").write_text(json.dumps(self.results, indent=1), encoding="utf-8")

    # Takes a screenshot with the name.
    def picture(self, name):
        systems.take_screenshot(self.output / f"{name.replace(' ', '-')}.png")

    # Starts the page with the query and waits until it is usable.
    def start(self, query):
        target, folder, version = self.arguments
        profile = self.page.command if self.page and target != HOST and target != "safari" else None

        if self.page:
            self.page.close()

        self.page = TrialPage(target, folder, version, query + self.fault, self.clock, self.device, profile)
        return self.page.open()

    # Runs every check.
    def run(self):
        self.check("opens", lambda: self.start("fresh=1")["marks"])

        if not self.results["opens"]["ok"]:
            return

        self.picture("1-start")
        self.check("tree shows mixed switches", self.mixed)

        for side in SIDES:
            self.check(f"drag docks at the {side} edge", lambda side=side: self.drag_to_side(side))

        self.check("drag docks beside another panel", self.drag_beside)
        self.check("drag docks as a tab", self.drag_into)
        self.check("drag onto a tab docks as a tab", self.drag_onto_tab)
        self.check("layout survives a restart", self.restart)
        self.check("opens again", lambda: self.start("fresh=1")["marks"])
        self.check("click opens and hides a strip", self.strip_by_mouse)
        self.check("keyboard reaches every part", self.reach)
        self.check("keyboard docks a panel", self.dock_by_keys)
        self.check("keyboard hides and opens a panel", self.hide_by_keys)
        self.check("keyboard drives the tree", self.tree_by_keys)
        self.check("number field by keys and drag", self.number)
        self.check("color picker", self.color)
        self.check("second column of switches", self.locks)
        self.check("editor shows, folds and completes", self.editor)
        self.check("tree scrolls without a long frame", self.scroll)
        self.check("search without a long frame", self.search)
        self.check("no error in the page", self.errors)

        if self.arguments[0] == HOST:
            self.check("accessibility tree", self.accessibility)

        self.check("memory", lambda: {"megabytes": self.page.memory(), "nodes": self.page.state()["nodes"]})

    # The categories of the tree have mixed switches.
    def mixed(self):
        states = self.page.state()["controls"]
        state = states["switch-Overworld"]["checked"]

        if state != "mixed":
            raise Failed(f"the switch of Overworld is {state}")

        return {name: found["checked"] for name, found in states.items() if name.startswith("switch-")
            and not name[7].isdigit()}

    # Drags the panel Generation status to the side of the page.
    def drag_to_side(self, side):
        state = self.page.state()
        left, top, right, bottom = inner(state)
        across, down = (left + right) / 2, (top + bottom) / 2
        end = {"left": (left + EDGE_INSET, down), "right": (right - EDGE_INSET, down),
            "top": (across, top + EDGE_INSET), "bottom": (across, bottom - EDGE_INSET - 1)}[side]
        return self.dragged("status", end, f"2-drag-{side}", f"the panel at the {side} edge",
            lambda state: at_side(state, "status", side))

    # Drags the panel by its tab to the end and waits until accept takes the page.
    def dragged(self, panel, end, picture, what, accept):
        before = self.page.state()

        if before["tabs"][panel] is None:
            raise Failed(f"the tab of {panel} is not shown")

        self.page.drag(middle(before["tabs"][panel]), end, lambda: self.picture(picture))
        events = {name: count - before["events"].get(name, 0)
            for name, count in self.page.state()["events"].items() if count != before["events"].get(name, 0)}

        try:
            state = self.page.wait(what, accept)
        except Failed as error:
            raise Failed(f"{error}; events {events}; from {before['tabs'][panel]} to {end}; "
                f"panel now {self.page.state()['panels'][panel]}") from error

        self.picture(f"{picture}-done")
        return {"place": state["panels"][panel], "events": events}

    # Drags the number field's panel to the right half of the editor.
    def drag_beside(self):
        left, top, width, height = self.page.state()["panels"]["editor"]
        return self.dragged("controls", (left + width * 0.9, top + height / 2), "3-drag-beside",
            "the panel beside the editor", lambda state: state["panels"]["controls"] and state["panels"]["editor"]
                and abs(state["panels"]["controls"][1] - state["panels"]["editor"][1]) < 5
                and abs(state["panels"]["controls"][3] - state["panels"]["editor"][3]) < 5
                and 0 <= state["panels"]["controls"][0] - sum(state["panels"]["editor"][::2]) < 20)

    # Drags the same panel onto the middle of the tree, where it becomes a tab.
    def drag_into(self):
        return self.dragged("controls", middle(self.page.state()["panels"]["areas"]), "4-drag-tab",
            "the panel as a tab over the tree", lambda state: state["panels"]["controls"]
                and state["panels"]["areas"] is None and state["tabs"]["areas"])

    # Drags the panel Generation status onto the tab of the editor, at the top of the page.
    def drag_onto_tab(self):
        return self.dragged("status", middle(self.page.state()["tabs"]["editor"]), "4-drag-onto-tab",
            "the panel as a tab over the editor", lambda state: state["panels"]["status"]
                and state["panels"]["editor"] is None and state["tabs"]["editor"])

    # Starts the page again and compares the places of the panels.
    def restart(self):
        before = self.page.state()
        # Chromium writes the local storage to the disk some seconds after a change.
        self.clock.sleep(7)
        after = self.start("")
        # A browser can show its bars in another size at the second start, which changes the size of the page.
        across, down = after["dock"][2] / before["dock"][2], after["dock"][3] / before["dock"][3]
        near = 3 if (across, down) == (1, 1) else 12

        for panel, place in before["panels"].items():
            if place:
                top = before["dock"][1]
                before["panels"][panel] = [place[0] * across, top + (place[1] - top) * down, place[2] * across,
                    place[3] * down]

        moved = {panel: (before["panels"][panel], after["panels"][panel]) for panel in before["panels"]
            if (before["panels"][panel] is None) != (after["panels"][panel] is None) or before["panels"][panel]
            and max(abs(a - b) for a, b in zip(before["panels"][panel], after["panels"][panel])) > near}

        if moved:
            raise Failed(f"these panels are elsewhere after the restart: {moved}")

        fresh = ("areas", "editor", "status", "controls")

        if all(after["panels"][panel] for panel in fresh):
            raise Failed("the page shows the first layout, so the saved one proves nothing")

        return after["panels"]

    # Opens the panel Results from its strip with a click and hides it with its button, then hides another panel.
    def strip_by_mouse(self):
        state = self.page.state()

        if not in_strip(state, "results"):
            raise Failed(f"Results is not in a strip: {state['tabs']['results']}")

        editor = state["panels"]["editor"]
        self.page.click(state["tabs"]["results"])
        state = self.page.wait("open strip", lambda state: state["panels"]["results"] is not None)
        self.picture("5-strip-open")
        over = state["panels"]["editor"] == editor
        self.page.click(state["tabs"]["results"])
        self.page.wait("closed strip", lambda state: in_strip(state, "results"))
        self.page.click_control("hide-status")
        state = self.page.wait("status in a strip", lambda state: in_strip(state, "status"))
        self.picture("6-strips")
        return {"opens over the page": over, "tab": state["tabs"]["status"]}

    # Presses Tab until the keys come around, and lists where they were.
    def reach(self):
        self.page.click_control("search")
        seen = []

        for _ in range(45):
            self.page.press(Key.TAB)
            self.clock.sleep(0.1)
            seen.append(self.page.state()["focus"])

        found = {word.split("|")[0] for word in seen}
        parts = {"tree", "editor", "scrubber", "number", "color", "menu-areas", "menu-editor", "menu-controls"}
        # The switch of a row is reached through the row, and the scrubber only with the mouse.
        missing = sorted(parts - found - {"scrubber"})
        tabs = sorted({word for word in seen if "|tab|" in word})
        listed = list(dict.fromkeys(seen))

        if missing:
            raise Failed(f"Tab does not reach {missing}; it reached {listed}")

        return {"tabs": tabs, "reached": listed}

    # Gives the control the keys by pressing Tab from the search box.
    def focus(self, name):
        self.page.click_control("search")

        for _ in range(45):
            if self.page.state()["focus"].split("|")[0] == name:
                return

            self.page.press(Key.TAB)
            self.clock.sleep(0.1)

        raise Failed(f"Tab never reached {name}")

    # Docks the editor's panel at the left through its menu.
    def dock_by_keys(self):
        self.focus("menu-controls")
        self.page.press(Key.ENTER)
        self.page.wait("open menu", lambda state: len(state["menu"]) == 5)
        self.picture("7-menu")
        self.page.press(Key.HOME)
        self.page.press(Key.ENTER)
        state = self.page.wait("the panel at the left", lambda state: at_side(state, "controls", "left"))
        state = self.page.wait("the keys on the moved tab", lambda state: "tab|Level adjustment" in state["focus"])
        return {"place": state["panels"]["controls"], "focus after": state["focus"]}

    # Hides the panel through its menu, and opens it with its tab in the strip.
    def hide_by_keys(self):
        self.focus("menu-controls")
        self.page.press(Key.ENTER)
        self.page.wait("open menu", lambda state: len(state["menu"]) == 5)
        self.page.press(Key.END)
        self.page.press(Key.ENTER)
        self.page.wait("the panel in a strip", lambda state: in_strip(state, "controls"))
        self.page.click_control("search")

        for _ in range(45):
            focus = self.page.state()["focus"]

            if "tab|Level adjustment" in focus:
                break

            # Within a strip the arrows move from tab to tab.
            self.page.press(Key.DOWN if "tab|Results" in focus else Key.TAB)
            self.clock.sleep(0.1)
        else:
            raise Failed("Tab never reached the tab in the strip")

        self.page.press(Key.ENTER)
        state = self.page.wait("the opened panel", lambda state: state["panels"]["controls"] is not None)
        return {"focus after": state["focus"]}

    # Moves in the tree with the arrows, presses a switch with Space, and closes a category.
    def tree_by_keys(self):
        self.focus("tree")
        self.page.press(Key.HOME)
        self.page.press(Key.DOWN)
        first = self.page.state()["focus"]
        before = self.page.state()["controls"]["switch-1_plain_grass"]["checked"]
        self.page.press(" ")
        self.page.wait("the pressed switch", lambda state: state["controls"]["switch-1_plain_grass"]["checked"]
            not in (before, None))
        self.page.press(Key.HOME)
        self.page.press(Key.LEFT)
        state = self.page.wait("the closed category", lambda state: "1_plain_grass" not in state["rows"])
        self.page.press(Key.END)
        last = self.page.wait("the last row with the keys", lambda state: "Human Bosses (Squad)" in state["focus"])
        self.page.press(Key.HOME)
        self.page.press(Key.RIGHT)
        self.page.wait("the open category", lambda state: "1_plain_grass" in state["rows"])
        return {"first": first, "rows closed": state["rows"], "last": last["focus"]}

    # Locks a whole category with a click, which leaves its other switch as it is.
    def locks(self):
        before = self.page.state()["controls"]

        if before["lock-Overworld"]["checked"] != "mixed":
            raise Failed(f"the lock of Overworld is {before['lock-Overworld']['checked']}")

        self.page.click_control("lock-Overworld")
        state = self.page.wait("the lock of every area in Overworld", lambda state: all(
            state["controls"][name]["checked"] == "true" for name in ("lock-Overworld", "lock-5_plain_forest")))
        kept = state["controls"]["switch-Overworld"]["checked"]

        if kept != before["switch-Overworld"]["checked"]:
            raise Failed(f"the other switch changed to {kept}")

        return "locked"

    # Changes the number with an arrow key and by a drag of its label.
    def number(self):
        self.start("fresh=1")
        self.page.click_control("number")
        self.page.press(Key.UP)
        state = self.page.wait("101", lambda state: state["controls"]["number"]["value"] == "101")
        left, top = middle(state["controls"]["scrubber"]["place"])
        self.page.drag((left, top), (left + 60, top), steps=12, locks=True)
        state = self.page.wait("a larger number", lambda state:
            float(state["controls"]["number"]["value"].replace(",", "")) > 110)
        return {"after a drag of 60": state["controls"]["number"]["value"]}

    # Opens the color picker, drags in its area and closes it.
    def color(self):
        before = self.page.state()["controls"]["hex"]["value"]
        self.page.click_control("color")
        state = self.page.wait("open picker", lambda state: state["controls"].get("color-area", {}).get("place"))
        left, top, width, height = state["controls"]["color-area"]["place"]
        self.page.drag((left + width / 2, top + height / 2), (left + width * 0.9, top + height * 0.2),
            lambda: self.picture("8-color"), 8)
        state = self.page.wait("another color", lambda state: state["controls"]["hex"]["value"] != before)
        self.page.press(Key.ESCAPE)
        self.page.wait("closed picker", lambda state: not state["controls"].get("color-area", {}).get("place"))
        return {"before": before, "after": state["controls"]["hex"]["value"]}

    # Reads the marks and names of the editor, completes a Pal and folds a block.
    def editor(self):
        state = self.page.state()

        if state["editor"]["marks"] != 1 or state["editor"]["chips"] < 1:
            raise Failed(f"marks and names are wrong: {state['editor']}")

        self.page.click(state["panels"]["editor"])
        self.page.press(*((Key.COMMAND, Key.UP) if systems.MAC else (Key.CONTROL, Key.HOME)))

        for _ in range(6):
            self.page.press(Key.DOWN)

        self.page.press(*((Key.COMMAND, Key.RIGHT) if systems.MAC else (Key.END,)))
        self.page.wait("the line of the first Pal", lambda state: "Key: SheepBall" in state["editor"]["text"])

        for _ in range(9):
            self.page.press(Key.SHIFT, Key.LEFT)

        self.page.type("Lam")
        state = self.page.wait("two completions", lambda state: len(state["editor"]["completions"]) == 2)
        self.picture("9-completion")
        completions = state["editor"]["completions"]
        self.clock.sleep(0.3)
        self.page.press(Key.ENTER)
        self.page.wait("the completed symbol", lambda state: "SheepBall" in state["editor"]["text"])
        self.page.press(Key.UP)
        self.page.press(*((Key.COMMAND, Key.ALT, "[") if systems.MAC else (Key.CONTROL, Key.SHIFT, "[")))
        self.page.wait("a folded block", lambda state: state["editor"]["folded"] == 1)
        self.picture("10-folded")
        return completions

    # Turns the wheel over the tree and measures the frames.
    def scroll(self):
        state = self.page.state()
        self.device.move_pointer(self.page.point(*middle(state["controls"]["tree"]["place"])))
        first = state["rows"][0]
        self.page.reset_frames()

        for _ in systems.turn_wheel(self.device, 40):
            self.clock.sleep(0.03)

        self.clock.sleep(0.5)
        state = self.page.state()

        if state["rows"][0] == first:
            raise Failed("the tree did not scroll")

        return self.frames(state)

    # Types in the search box and measures the frames.
    def search(self):
        self.page.click_control("search")
        self.page.reset_frames()
        self.page.type("volcano", 0.15)
        state = self.page.wait("only volcanoes", lambda state: state["controls"]["search"]["value"] == "volcano"
            and all("volcano" in row for row in state["rows"] if row[0].isdigit()))
        self.clock.sleep(0.4)
        self.picture("11-search")
        return self.frames(self.page.state())

    # The frames since the last reset, which fail when one took longer than the limit.
    def frames(self, state):
        frames = {"longest": round(state["frames"]["longest"], 1), "count": state["frames"]["count"]}

        if frames["longest"] > FRAME_LIMIT:
            raise Failed(f"a frame took {frames['longest']} ms")

        return frames

    # The page threw nothing.
    def errors(self):
        errors = [error for error in self.page.state()["errors"] if "ResizeObserver loop" not in error]

        if errors:
            raise Failed(str(errors))

        return self.page.state()["errors"]

    # Writes what the system tells a screen reader.
    def accessibility(self):
        systems.accessibility_lines(self.page.process.pid)
        self.clock.sleep(2)
        lines = systems.accessibility_lines(self.page.process.pid)
        (self.output / "accessibility.txt").write_text("\n".join(lines), encoding="utf-8")

        if not any("Search areas" in line for line in lines):
            raise Failed(f"the tree of {len(lines)} lines does not name the search box")

        return {"lines": len(lines)}


# Runs the trial and fails when a check failed.
def main():
    trial = Trial(*sys.argv[1:5], sys.argv[5] if len(sys.argv) > 5 else "")

    try:
        trial.run()
    finally:
        if trial.page:
            trial.page.close()

    failed = [name for name, result in trial.results.items() if not result["ok"]]
    print(f"{len(trial.results) - len(failed)} of {len(trial.results)} checks passed.")

    if failed or len(trial.results) < 2:
        raise SystemExit(f"Failed: {', '.join(failed)}")


main()
