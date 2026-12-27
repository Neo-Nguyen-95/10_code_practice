"""AI tutor: a floating chat on every page, answered by my local `claude` CLI.

It runs `claude -p` (print mode), so answers come from my Claude subscription, not
paid API calls. ANTHROPIC_API_KEY is removed from the environment so the CLI can
never switch to API billing.

Pages tell the tutor what I'm looking at with set_context() (the open lesson) and
exercise_context() (an exercise's code and last result). The exercise I last ran or
edited is the one sent; see focus().

Chats are saved in tutor_chats.json next to this file (git-ignored):

    chats  [{"id", "title", "session_id", "created",
             "messages": [{"role": "user"|"assistant", "text", "model", "context"}]}]

Each chat is one Claude session, continued with `--resume`, so the model remembers
earlier questions even when I switch models between them.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import streamlit as st

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
CHATS_FILE = HERE / "tutor_chats.json"
# The CLI runs from its own folder, so tutor sessions don't fill the repo's
# `claude --resume` list. --add-dir still lets it read the lessons.
WORK_DIR = Path.home() / ".learning-tutor"

MODELS = {"Opus": "opus", "Sonnet": "sonnet", "Haiku": "haiku"}   # CLI aliases: always the latest models
TIMEOUT_S = 300

TUTOR_PROMPT = """You are my programming tutor inside my learning tracker app.
I'm working through a CS foundation path: SQL, Python, Clean Code (Robert C. Martin) with
Python examples, and FastAPI microservices (current FastAPI and Pydantic v2).
- Explain with small, concrete examples. Keep answers short; I can ask for more.
- When I'm working on an exercise, give hints and point at the problem first. Only give the full
  solution if I ask for it explicitly.
- When a <context> block is included, it shows the page, lesson, my current code and test results.
  Lesson files are markdown under cs-foundation/lessons/; you may read them for detail.
- You can only read files. Never suggest that you changed anything."""

CSS = """<style>
.st-key-tutor_fab {
  position: fixed; bottom: 1.5rem; right: 1.5rem; z-index: 1000;
  width: auto !important;
}
.st-key-tutor_fab button { box-shadow: 0 4px 14px rgba(0, 0, 0, 0.18); }
[data-testid="stPopoverBody"]:has(.st-key-tutor_panel) {
  width: min(640px, 92vw); max-width: none; max-height: calc(100vh - 7rem); overflow-y: auto;
}
</style>"""


# ---------------------------------------------------------------------------
# Backend: run the CLI and stream its answer
# ---------------------------------------------------------------------------

@dataclass
class Done:
    """The end of an answer: the CLI's final `result` event, or an error."""
    session_id: str | None
    text: str = ""
    error: str | None = None
    seconds: float = 0.0


def cli_path() -> str | None:
    return shutil.which("claude") or next(
        (str(p) for p in [Path.home() / ".local/bin/claude", Path.home() / ".claude/local/claude"] if p.exists()),
        None)


def build_prompt(question: str, context: str) -> str:
    return f"<context>\n{context.strip()}\n</context>\n\n{question}" if context.strip() else question


def stream_answer(question: str, context: str, model: str, session_id: str | None) -> Iterator[str | Done]:
    """Yield the answer's text as it arrives, then one Done record."""
    exe = cli_path()
    if not exe:
        yield Done(session_id, error="The `claude` CLI was not found. Install Claude Code and log in with `claude`.")
        return
    WORK_DIR.mkdir(exist_ok=True)
    cmd = [exe, "-p", "--model", model,
           "--output-format", "stream-json", "--verbose", "--include-partial-messages",
           "--append-system-prompt", TUTOR_PROMPT,
           "--tools", "Read", "--add-dir", str(REPO_ROOT)]
    if session_id:
        cmd += ["--resume", session_id]
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}

    start = time.monotonic()
    with tempfile.TemporaryFile("w+", encoding="utf-8") as err:
        proc = subprocess.Popen(cmd, cwd=WORK_DIR, env=env, text=True, encoding="utf-8",
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err)
        timer = threading.Timer(TIMEOUT_S, proc.kill)
        timer.start()
        try:
            proc.stdin.write(build_prompt(question, context))
            proc.stdin.close()
            result, wrote, new_message = None, False, False
            for line in proc.stdout:
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                kind = event.get("type")
                if kind == "stream_event":
                    inner = event["event"]
                    if inner.get("type") == "message_start":
                        new_message = True          # text after a tool call starts a new paragraph
                    elif inner.get("type") == "content_block_delta" and inner["delta"].get("type") == "text_delta":
                        if new_message and wrote:
                            yield "\n\n"
                        new_message, wrote = False, True
                        yield inner["delta"]["text"]
                elif kind == "result":
                    result = event
            proc.wait()
        finally:
            timer.cancel()
            if proc.poll() is None:
                proc.kill()
        seconds = time.monotonic() - start
        if result and not result.get("is_error"):
            yield Done(result.get("session_id") or session_id, result.get("result", ""), seconds=seconds)
            return
        err.seek(0)
        detail = (result or {}).get("result") or err.read().strip()[-1500:]
        if proc.returncode and proc.returncode < 0:
            detail = f"No answer after {TIMEOUT_S} s, so it was stopped."
        yield Done(session_id, error=detail or f"The CLI exited with code {proc.returncode}.", seconds=seconds)


# ---------------------------------------------------------------------------
# Chat storage
# ---------------------------------------------------------------------------

def load_chats(path: Path = CHATS_FILE) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8")).get("chats", [])


def save_chat(chat: dict, path: Path = CHATS_FILE) -> None:
    chats = [c for c in load_chats(path) if c["id"] != chat["id"]]
    chats.insert(0, chat)                                   # newest first
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"chats": chats}, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)                                       # same atomic swap as store.save


def new_chat() -> dict:
    return {"id": uuid.uuid4().hex[:12], "title": "New chat", "session_id": None,
            "created": datetime.now().isoformat(timespec="seconds"), "messages": []}


def _title(question: str) -> str:
    line = " ".join(question.split())
    return line if len(line) <= 48 else line[:47] + "…"


# ---------------------------------------------------------------------------
# Page context
# ---------------------------------------------------------------------------

def clear_context(page: str) -> None:
    """Called once per full run, before the page draws, so stale context never leaks."""
    st.session_state["tutor_ctx"] = {"page": page, "label": page, "text": f"Page: {page}", "exercises": {}}


def _ctx() -> dict:
    return st.session_state.setdefault("tutor_ctx", {"page": "", "label": "", "text": "", "exercises": {}})


def set_context(label: str, text: str) -> None:
    """What the page shows, e.g. the open lesson. Added after the page name."""
    ctx = _ctx()
    ctx["label"] = " · ".join(filter(None, [ctx["page"], label]))
    ctx["text"] = "\n".join(filter(None, [f"Page: {ctx['page']}" if ctx["page"] else "", text]))


def exercise_context(key: str, label: str, text: str) -> None:
    _ctx()["exercises"][key] = (label, text)


def focus(key: str) -> None:
    """Mark an exercise as the one I'm working on (called when I run or edit it)."""
    st.session_state["tutor_focus"] = key


def current_context() -> tuple[str, str]:
    ctx = _ctx()
    label, text = ctx.get("label", ""), ctx.get("text", "")
    exercise = ctx["exercises"].get(st.session_state.get("tutor_focus", ""))
    if exercise:
        label, text = f"{label} · {exercise[0]}", f"{text}\n\n{exercise[1]}"
    return label, text


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------

def tutor_widget() -> None:
    st.html(CSS)
    with st.container(key="tutor_fab"):
        with st.popover("Tutor", icon=":material/school:", type="primary", key="tutor_popover"):
            _panel()


@st.fragment
def _panel() -> None:
    with st.container(key="tutor_panel"):
        if not cli_path():
            st.error("The `claude` CLI was not found. Install Claude Code and run `claude` once to log in.",
                     icon=":material/error:")
            return

        chats = load_chats()
        chat = _active_chat(chats)

        with st.container(horizontal=True, vertical_alignment="center"):
            model = st.segmented_control("Model", list(MODELS), default="Opus", required=True, key="tutor_model",
                                         label_visibility="collapsed") or "Opus"
            if chats:
                ids = [c["id"] for c in chats]
                options = ids if chat["id"] in ids else [chat["id"], *ids]
                titles = {c["id"]: c["title"] for c in chats} | {chat["id"]: chat["title"]}
                picked = st.selectbox("Chat", options, index=options.index(chat["id"]), key="tutor_pick",
                                      format_func=titles.get, label_visibility="collapsed", width="stretch")
                if picked != chat["id"]:
                    st.session_state["tutor_chat"] = next(c for c in chats if c["id"] == picked)
                    st.rerun(scope="fragment")
            if st.button("New", icon=":material/add_comment:", type="tertiary", key="tutor_new", help="New chat"):
                st.session_state["tutor_chat"] = new_chat()
                st.session_state.pop("tutor_pick", None)
                st.rerun(scope="fragment")

        label, context = current_context()
        send_ctx = st.toggle(f"Send context: {label}" if label else "Send context", value=True,
                             key="tutor_send_ctx", disabled=not context,
                             help="What the tutor sees with your question: the page, the open lesson, "
                                  "and the exercise you last ran or edited (code + results).")

        box = st.container(height=340, border=False)
        with box:
            if not chat["messages"]:
                st.caption("Ask anything: a concept, an error message, why a test fails, or a hint.")
            for msg in chat["messages"]:
                with st.chat_message(msg["role"], avatar=":material/school:" if msg["role"] == "assistant" else None):
                    st.markdown(msg["text"])
                    if msg["role"] == "assistant":
                        st.caption(msg.get("model", ""))

        question = st.chat_input("Ask the tutor…", key="tutor_input")
        if question:
            _ask(chat, question, model, context if send_ctx else "", label if send_ctx else "", box)


def _active_chat(chats: list[dict]) -> dict:
    chat = st.session_state.get("tutor_chat")
    if chat is None:
        chat = chats[0] if chats else new_chat()       # continue the latest chat after a refresh
        st.session_state["tutor_chat"] = chat
    return chat


def _ask(chat: dict, question: str, model: str, context: str, label: str, box) -> None:
    chat["messages"].append({"role": "user", "text": question, "context": label})
    if chat["title"] == "New chat":
        chat["title"] = _title(question)
    done = Done(chat["session_id"])

    def text_only() -> Iterator[str]:
        nonlocal done
        for part in stream_answer(question, context, MODELS[model], chat["session_id"]):
            if isinstance(part, Done):
                done = part
            else:
                yield part

    with box:
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant", avatar=":material/school:"):
            with st.spinner(f"{model} is thinking…"):
                streamed = st.write_stream(text_only())
            if done.error:
                st.error(done.error, icon=":material/error:")

    if done.error:
        chat["messages"].pop()                          # keep the chat clean; the question can be asked again
        return
    chat["session_id"] = done.session_id
    text = done.text or (streamed if isinstance(streamed, str) else "")
    chat["messages"].append({"role": "assistant", "text": text, "model": f"{model} · {done.seconds:.0f} s"})
    save_chat(chat)
    st.session_state.pop("tutor_pick", None)   # the chat list was reordered
    st.rerun(scope="fragment")
