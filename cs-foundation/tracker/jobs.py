"""The Data Job section: a career roadmap read from ../data-job/roadmap.md.

The Markdown file is the content; this module only draws it.

    # Tab title                 → one tab on the page
    ## Stage title              → one stage (a box with its own progress bar when it has items)
    - [ ] Something to do {#id} → a checkbox; ticks are saved in progress.json under "jobs"
      indented line             → small print under the checkbox above

Everything else is plain Markdown. Give items an explicit {#id} so a tick survives
editing the text; without one, the id is made from the text.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import streamlit as st

import store
import tutor
from lessons import _unique, slugify
from views import flash, get_ctx

ROADMAP_FILE = Path(__file__).resolve().parent.parent / "data-job" / "roadmap.md"
ITEM_RE = re.compile(r"^- \[[ xX]\] (.+?)(?:\s*\{#([a-z0-9-]+)\})?\s*$")


@dataclass
class Item:
    id: str
    text: str
    line: int                  # 0-based line number in the file
    details: list[str] = field(default_factory=list)


@dataclass
class Stage:
    title: str
    blocks: list[str | Item] = field(default_factory=list)   # Markdown chunks and items, in order

    @property
    def items(self) -> list[Item]:
        return [b for b in self.blocks if isinstance(b, Item)]


@dataclass
class Tab:
    title: str
    stages: list[Stage] = field(default_factory=list)   # the first stage has an empty title: text before any ##

    @property
    def items(self) -> list[Item]:
        return [i for s in self.stages for i in s.items]


def parse_roadmap(text: str) -> list[Tab]:
    tabs: list[Tab] = []
    seen: dict[str, int] = {}
    chunk: list[str] = []
    in_fence = False

    def stage() -> Stage:
        if not tabs:
            tabs.append(Tab(""))
        if not tabs[-1].stages:
            tabs[-1].stages.append(Stage(""))
        return tabs[-1].stages[-1]

    def flush() -> None:
        body = "\n".join(chunk).strip("\n")
        if body.strip():
            stage().blocks.append(body)
        chunk.clear()

    for n, line in enumerate(text.splitlines()):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
        if in_fence or line.lstrip().startswith(("```", "~~~")):
            chunk.append(line)
            continue
        if line.startswith("# "):
            flush()
            tabs.append(Tab(line[2:].strip(), [Stage("")]))
        elif line.startswith("## "):
            flush()
            stage()   # make sure a tab exists
            tabs[-1].stages.append(Stage(line[3:].strip()))
        elif match := ITEM_RE.match(line):
            flush()
            label, explicit = match.groups()
            stage().blocks.append(Item(_unique(explicit or slugify(label), seen), label, n))
        elif line.startswith("  ") and line.strip() and stage().blocks and isinstance(stage().blocks[-1], Item) \
                and not chunk:
            stage().blocks[-1].details.append(line.strip())
        else:
            chunk.append(line)
    flush()
    for tab in tabs:
        tab.stages = [s for s in tab.stages if s.title or s.blocks]
    return tabs


def with_ticks(text: str, tabs: list[Tab], done: dict) -> str:
    """The file with each checkbox shown as ticked or not (for the tutor), ids removed."""
    lines = text.splitlines()
    for tab in tabs:
        for item in tab.items:
            box = "[x]" if item.id in done else "[ ]"
            lines[item.line] = f"- {box} {item.text}"
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------

def _on_toggle(item: Item, key: str, stage: Stage) -> None:
    checked = st.session_state[key]

    def change(s: dict) -> None:
        if checked:
            s["jobs"][item.id] = {"date": date.today().isoformat(), "title": item.text}
        else:
            s["jobs"].pop(item.id, None)

    state = store.update(change)
    if checked:
        n = sum(i.id in state["jobs"] for i in stage.items)
        if n == len(stage.items):
            flash(f"{stage.title}: complete!", "🎉", balloons=True)
        else:
            flash(f"Done · {n}/{len(stage.items)} in {stage.title}", "✅")


def _stage_view(stage: Stage, done: dict, tab_i: int) -> None:
    for block in stage.blocks:
        if isinstance(block, str):
            st.markdown(block)
            continue
        key = f"job:{tab_i}:{block.id}"
        tick = done.get(block.id)
        label = block.text + (f"  :green[· {date.fromisoformat(tick['date']):%d %b %Y}]" if tick else "")
        st.checkbox(label, value=bool(tick), key=key, on_change=_on_toggle, args=(block, key, stage))
        if block.details:
            st.caption("  \n".join(block.details))


def roadmap_page() -> None:
    ctx = get_ctx()
    done = ctx.state.get("jobs", {})
    st.title("Data Job roadmap", anchor=False)
    st.caption("What Vietnamese employers ask for in senior data roles, and my staged plan to get there. "
               f"Content: `{ROADMAP_FILE.relative_to(ROADMAP_FILE.parents[2])}`, so edit it there.")
    if not ROADMAP_FILE.exists():
        st.info(f"Add the roadmap at `{ROADMAP_FILE}`.", icon=":material/route:")
        return
    text = ROADMAP_FILE.read_text(encoding="utf-8")
    tabs = parse_roadmap(text)
    tutor.set_context("Data Job roadmap", "My career roadmap (ticked = done):\n\n" + with_ticks(text, tabs, done))

    items = [i for t in tabs for i in t.items]
    if items:
        n = sum(i.id in done for i in items)
        st.progress(n / len(items), text=f"Roadmap progress · {n} / {len(items)} items")

    for tab_i, (tab, container) in enumerate(zip(tabs, st.tabs([t.title or "Roadmap" for t in tabs]))):
        with container:
            open_set = False   # expand the first stage that is not finished
            for stage in tab.stages:
                if not stage.items:
                    if stage.title:
                        st.subheader(stage.title, anchor=False)
                    _stage_view(stage, done, tab_i)
                    continue
                n = sum(i.id in done for i in stage.items)
                finished = n == len(stage.items)
                expand = not finished and not open_set
                open_set |= expand
                icon = ":material/check_circle:" if finished else ":material/radio_button_unchecked:"
                with st.expander(f"{stage.title} · {n}/{len(stage.items)}", expanded=expand, icon=icon):
                    st.progress(n / len(stage.items))
                    _stage_view(stage, done, tab_i)
