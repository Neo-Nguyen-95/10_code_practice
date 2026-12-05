---
title: The shell — paths, pipes, exit codes and your first script
phase: 0
week: 1
minutes: 120
summary: Move around and combine small tools in the terminal, understand streams, exit codes, quoting and globs, and write a real script for the question bank.
---

## How to use this lesson

This week's goal is to be **comfortable in the terminal**. Every later phase runs through it: Git, Docker, `uv`, Postgres, AWS, Airflow. You don't need to memorise flags. You need a correct mental model of a few ideas: paths, streams, pipes, exit codes, quoting and globs.

Work in this order:

1. **Read and watch** the lectures below (theory session 1–2).
2. Do the **material's own exercises** (they're good: Missing Semester has an *Exercises* section at the end of every lecture), and tick them off here.
3. Work through the **concept sections**: each has quick checks, and some have a Python exercise that rebuilds a shell idea in the language you already know well.
4. Finish with the **challenges**: your cheat sheet, a script for the question bank, and this week's project tasks.

Keep a terminal open next to the app the whole time and try every command you read.

## Read and watch

[MIT Missing Semester, 2026 edition](https://missing.csail.mit.edu/2026/):

| Lecture | What to focus on |
|---|---|
| [1. Course overview + the shell](https://missing.csail.mit.edu/2026/course-shell/) | Paths, `ls -l`, redirection, pipes, the bash language (variables, quoting, `if`, loops, functions) |
| [2. Command-line environment](https://missing.csail.mit.edu/2026/command-line-environment/) | Arguments and globs, environment variables, return codes, signals and job control, files and permissions, aliases and dotfiles. Skim SSH and tmux for now (Phase 4 uses SSH) |
| [3. Development environment and tools](https://missing.csail.mit.edu/2026/development-environment/) | The Vim part (modes, motions, operators) and what a language server gives you. You don't have to switch editors |

> The plan's "lectures 1–3" are these three. The [2020 edition](https://missing.csail.mit.edu/2020/) has a separate *Shell Tools and Scripting* lecture with good extra exercises (`marco`/`polo`, the flaky-script loop) if you want more practice.

## The material's own exercises

```challenge
title: Missing Semester lecture 1 exercises
Open the *Exercises* section at the end of [lecture 1](https://missing.csail.mit.edu/2026/course-shell/). Do at least these. Write each answer or command in your notes.
- [ ] 3–4: globs (`*.txt`, `file?.txt`, `{a,b,c}.txt`) and the three kinds of quotes
- [ ] 5–6: redirect stdout and stderr to separate files; create a folder only if it's missing
- [ ] 7: explain why `cd` has to be a shell builtin, not a program
- [ ] 8–11: the small scripts (`test -f`, `chmod +x`, `set -x`, a dated backup copy)
- [ ] 13–14: the 5 most common file extensions in your home folder; `find` + `xargs` with `-print0` / `-0`
- [ ] 17–18: the `awk` column exercise and the "top commands from history" report
> Exercises 15–16 (`curl` + `grep`, `jq`) are worth doing too. `jq` comes back when you work with JSON APIs in Phase 3.
```

```challenge
title: Missing Semester lecture 2 exercises
From the *Exercises* in [lecture 2](https://missing.csail.mit.edu/2026/command-line-environment/), each subsection has its own short list:
- [ ] Arguments and globs (all)
- [ ] Environment variables and return codes (all)
- [ ] Signals and job control (all): `Ctrl-C`, `Ctrl-Z`, `jobs`, `fg`, `bg`, `kill`
- [ ] Files and permissions
- [ ] Aliases and dotfiles: at least the first two. Put your dotfiles (`.zshrc`) in a Git repo later this week
> Skip the SSH and terminal-multiplexer exercises for now. They come back in Phase 4, when you have a server to log in to.
```

```challenge
title: Missing Semester lecture 3 exercises
From [lecture 3](https://missing.csail.mit.edu/2026/development-environment/):
- [ ] Run `vimtutor` in your terminal (lessons 1–3 at least) so you can survive in Vim: it opens during `git commit` and on servers
- [ ] Exercise 3: make sure VS Code has the Python extension and a language server (Pylance) plus the Ruff extension, working on a real project
- [ ] Exercise 1 (optional): turn on Vim mode in VS Code for a week and decide if you like it
```

## 1. Paths and permissions

Everything in the filesystem has a **path**. An **absolute** path starts at the root, `/` (`/Users/you/code`). A **relative** path starts at the current directory (`code/quizlab`). Shortcuts: `.` is here, `..` is the parent, `~` is your home, and `cd -` goes back to the previous directory.

`ls -l` shows a **mode string** for every entry:

```
-rwxr-x---  1 you  staff  220 Dec  5 10:00 check.sh
drwxr-xr-x  4 you  staff  128 Dec  5 09:58 data
```

The first character is the type (`-` file, `d` directory, `l` link). Then come three groups of `rwx`: for the **owner** (user), the **group**, and **others**. For a directory, `x` means "may enter it".

Each group is also a number: `r` = 4, `w` = 2, `x` = 1, added up. So `rwx` = 7, `r-x` = 5, `---` = 0, and `-rwxr-x---` is `750`. That's why you see `chmod 755 script.sh` and `chmod 600 ~/.ssh/id_ed25519`.

A file needs the `x` bit to run as `./script.sh`. The **shebang**, its first line (`#!/usr/bin/env bash`), tells the kernel which interpreter runs it.

```quiz
`./deploy.sh` fails with `Permission denied`, but `bash deploy.sh` works. Why?
- [ ] The shebang line is missing
- [x] The file has no execute (`x`) permission; `bash deploy.sh` runs `bash`, which only needs to *read* the file
- [ ] You need `sudo` to run scripts
- [ ] The file is in the wrong directory
> `./deploy.sh` asks the kernel to *execute* the file, which needs the `x` bit (`chmod +x deploy.sh`). `bash deploy.sh` executes `bash` (which is executable) and passes your file as an argument to read.
```

```quiz
Which mode should a private SSH key or a `.env` file with passwords have?
- [ ] `777`
- [ ] `755`
- [x] `600`
- [ ] `644`
> `600` = `rw-------`: only the owner can read and write. SSH even refuses to use a private key that others can read.
```

```py-exercise
title: Mode string to octal
check: no_magic_numbers
hint: Skip the first character (the file type). Then the string is three groups of three characters.
hint: For each group, add 4 for `r`, 2 for `w` and 1 for `x`. A `-` adds nothing.
hint: Put the weights in a module-level dict like `{"r": 4, "w": 2, "x": 1}`, so the check for magic numbers passes.
Write `mode_to_octal(mode)`. It takes a mode string from `ls -l`, like `"-rwxr-x---"`, and returns the octal permission digits as a string, like `"750"`. The first character (file type) can be anything.

Use no unexplained numbers inside the function: give them names at module level.
--- starter
def mode_to_octal(mode):
    ...
--- tests
def test_script():
    assert mode_to_octal("-rwxr-x---") == "750"


def test_directory():
    assert mode_to_octal("drwxr-xr-x") == "755"


def test_private_key():
    assert mode_to_octal("-rw-------") == "600"


def test_extremes():
    assert mode_to_octal("----------") == "000"
    assert mode_to_octal("-rwxrwxrwx") == "777"
--- solution
PERMISSION_VALUES = {"r": 4, "w": 2, "x": 1}
GROUP_SIZE = 3


def mode_to_octal(mode):
    permissions = mode[1:]
    groups = [permissions[start:start + GROUP_SIZE] for start in range(0, len(permissions), GROUP_SIZE)]
    return "".join(str(group_value(group)) for group in groups)


def group_value(group):
    return sum(PERMISSION_VALUES.get(letter, 0) for letter in group)
```

## 2. Streams and redirection

Every program starts with three open streams: **stdin** (0, input), **stdout** (1, normal output) and **stderr** (2, errors and progress). By default all three are connected to your terminal, which is why errors and output look mixed together.

| You write | Meaning |
|---|---|
| `cmd > out.txt` | stdout to a file (overwrite) |
| `cmd >> out.txt` | stdout to a file (append) |
| `cmd 2> err.txt` | stderr to a file |
| `cmd > all.txt 2>&1` | stdout to the file, then stderr to *wherever stdout points now* |
| `cmd < in.txt` | stdin from a file |
| `cmd1 \| cmd2` | stdout of `cmd1` becomes stdin of `cmd2` |

Redirections are read **left to right**, and `2>&1` copies where stream 1 points *at that moment*.

```quiz
You run `ls /tmp /nope 2>&1 > out.txt`. Where does the error message about `/nope` go?
- [ ] Into `out.txt`
- [x] To the terminal
- [ ] It's discarded
- [ ] Into a file named `1`
> Left to right: first `2>&1` points stderr at what stdout points to *right now*, which is the terminal. Then `> out.txt` moves only stdout to the file. To capture both, write `ls /tmp /nope > out.txt 2>&1`.
```

```quiz
Why do well-behaved programs print errors to **stderr** instead of stdout?
- [ ] stderr is faster
- [x] So a pipe or a `>` redirect carries only the real data, and errors still reach the person at the terminal
- [ ] stdout can't show red text
- [ ] The shell deletes stdout when a program fails
> If `grep` printed "file not found" on stdout, the next command in the pipe would treat that message as data. The same applies to your own Python scripts: `print(..., file=sys.stderr)` or `logging` for messages, stdout for results.
```

## 3. Pipes: small tools, one job each

A pipeline is a data pipeline, the same thing you do in pandas, just with text lines:

```bash
cut -d, -f2 questions.csv | sort | uniq -c | sort -rn | head -5
#   select column           group+count     order by count desc  limit 5
```

One detail catches everyone: **`uniq` only merges *adjacent* duplicate lines.** That's why `sort` always comes before `uniq`. `uniq -c` prefixes each line with its count.

```quiz
What does `printf 'a\nb\na\n' | uniq -c` print?
- [ ] `2 a` and `1 b`
- [x] `1 a`, `1 b` and `1 a`
- [ ] `1 b` and `2 a`
- [ ] An error, because the input isn't sorted
> `uniq` compares each line only with the line before it. The two `a` lines aren't next to each other, so they're counted separately. `sort | uniq -c` gives `2 a` and `1 b`.
```

```py-exercise
title: sort | uniq -c | sort -rn | head
check: forbid Counter
hint: In `uniq_c`, walk the lines and keep a list of `(count, line)` pairs. If the line equals the last pair's line, add 1 to it; otherwise start a new pair.
hint: `top` sorts the lines, calls `uniq_c`, then sorts by count, largest first. Python's sort is *stable*, so equal counts stay in alphabetical order.
hint: `sorted(pairs, key=lambda pair: -pair[0])` sorts by count, descending.
Rebuild the classic pipeline in Python, without `collections.Counter`, so you understand each step.

- `uniq_c(lines)` behaves like `uniq -c`: it returns a list of `(count, line)` tuples, merging only **adjacent** equal lines.
- `top(lines, n)` behaves like `sort | uniq -c | sort -rn | head -n`: it returns the `n` most frequent lines as `(count, line)` tuples, most frequent first. Break ties alphabetically. It must use `uniq_c`.
--- starter
def uniq_c(lines):
    ...


def top(lines, n):
    ...
--- tests
def test_uniq_merges_only_adjacent_lines():
    assert uniq_c(["a", "a", "b", "a"]) == [(2, "a"), (1, "b"), (1, "a")]


def test_uniq_of_nothing():
    assert uniq_c([]) == []


def test_top_counts_after_sorting():
    lines = ["git", "ls", "git", "cd", "git", "ls"]
    assert top(lines, 2) == [(3, "git"), (2, "ls")]


def test_top_breaks_ties_alphabetically():
    assert top(["b", "a", "c", "a", "b"], 3) == [(2, "a"), (2, "b"), (1, "c")]


def test_top_with_n_bigger_than_the_data():
    assert top(["x"], 5) == [(1, "x")]
--- solution
def uniq_c(lines):
    counts = []
    for line in lines:
        if counts and counts[-1][1] == line:
            counts[-1] = (counts[-1][0] + 1, line)
        else:
            counts.append((1, line))
    return counts


def top(lines, n):
    counted = uniq_c(sorted(lines))
    return sorted(counted, key=lambda pair: -pair[0])[:n]
```

## 4. Exit codes: how programs say "it worked"

Every program ends with an **exit code**: `0` means success, and anything from `1` to `255` means some kind of failure. The shell stores the last one in `$?`. This is how scripts, `make`, CI pipelines and Docker health checks decide whether a step passed.

- `cmd1 && cmd2` runs `cmd2` only if `cmd1` **succeeded** (exit 0).
- `cmd1 || cmd2` runs `cmd2` only if `cmd1` **failed**.
- `if grep -q ERROR app.log; then ...` tests the exit code. `grep` exits 0 when it finds a match.
- In scripts, start with `set -euo pipefail`. `-e` stops at the first failing command, `-u` makes unset variables an error, and `pipefail` makes a pipeline fail if *any* step fails, not only the last.

```quiz
`mkdir /tmp/demo && cd /tmp/demo || echo "could not set up"`. `/tmp/demo` already exists. What happens?
- [ ] It changes into `/tmp/demo` silently
- [x] `mkdir` fails, so `cd` is skipped, and "could not set up" is printed
- [ ] It deletes and recreates the folder
- [ ] Nothing at all
> `mkdir` exits non-zero because the folder exists, so `&& cd` doesn't run, and `||` sees the failure. `mkdir -p /tmp/demo && cd /tmp/demo` is the robust version: `-p` succeeds if the folder already exists.
```

```quiz
In Python, how does your script give the shell a non-zero exit code?
- [ ] `return 1` at the end of the file
- [x] `sys.exit(1)`, or an uncaught exception (Python then exits with 1)
- [ ] `print("error")`
- [ ] It can't; only shell scripts have exit codes
> `sys.exit(code)` sets it. An uncaught exception prints a traceback and exits with 1. A CLI that hides failures behind exit code 0 breaks every pipeline and CI job that calls it, so remember this when you build the `quizlab` CLI in Phase 1.
```

## 5. Variables, arguments and quoting

```bash
name="quiz lab"          # no spaces around =
echo "Hello $name"       # double quotes: variables expand  -> Hello quiz lab
echo 'Hello $name'       # single quotes: everything literal -> Hello $name
echo "Today is $(date +%F)"   # $( ) inserts a command's output
```

Inside a script, `$1`, `$2` … are the arguments, `$#` is how many there are, and `"$@"` is all of them, each kept as one word. **Quote your variables**: `rm $file` with `file="my notes.txt"` tries to delete two files, `my` and `notes.txt`.

```quiz
A script runs `cp $1 backup/`, and you call it with `./save.sh "exam answers.csv"`. What happens?
- [ ] It copies `exam answers.csv` into `backup/`
- [x] `cp` gets two arguments, `exam` and `answers.csv`, and fails (or copies the wrong files)
- [ ] The shell refuses to run the script
- [ ] It copies the file and renames it
> Unquoted `$1` is split on spaces after it's expanded. Write `cp "$1" backup/`. The tool `shellcheck` warns about this automatically. Install it (`brew install shellcheck`) and run it on every script you write.
```

## 6. Globs are not regular expressions

The shell expands **globs** *before* the program runs: `ls *.csv` really runs `ls a.csv b.csv`. In a glob, `*` means "any characters (even none)" and `?` means "exactly one character". In a regex (`grep`, Python's `re`), `*` means "the previous thing, zero or more times", and `.` means any one character.

| Pattern | Glob means | Regex means |
|---|---|---|
| `*.csv` | anything ending in `.csv` | (invalid: nothing before `*`) |
| `q?.txt` | `q1.txt`, `qa.txt` | an optional `q`, any one character, then `txt` (so it matches `notes_txt`) |
| `a.*` | names starting with `a.` | `a` followed by anything |

```quiz
You run `grep "*.log" notes.txt` to find lines mentioning log files, and get nothing useful. Why?
- [x] `grep` reads the pattern as a **regex**, where `*` and `.` mean something else; use `grep "\.log" notes.txt`
- [ ] The shell expanded `*.log` into file names first
- [ ] `grep` can't search for dots
- [ ] You need `grep -r`
> The double quotes stop the shell from expanding the glob, so `grep` receives `*.log` as a regex. In a regex, `.` is any character and `\.` is a literal dot.
```

```py-exercise
title: Write your own glob matcher
check: forbid fnmatch
check: forbid re
hint: Think recursively. Compare the first character of the pattern with the first character of the name.
hint: `?` matches any one character; a normal character must be equal. `*` either matches nothing (skip the `*`) or eats one character of the name (keep the `*`).
hint: The base case: an empty pattern matches only an empty name.
Write `glob_match(pattern, name)` that returns `True` if `name` matches the shell glob `pattern`. Support `*` (any characters, including none) and `?` (exactly one character). Every other character matches only itself.

Don't use `fnmatch` or `re`: the point is to see how the matching works.
--- starter
def glob_match(pattern, name):
    ...
--- tests
def test_star_matches_any_suffix():
    assert glob_match("*.csv", "questions.csv")
    assert not glob_match("*.csv", "questions.json")


def test_star_matches_nothing_too():
    assert glob_match("q*", "q")
    assert glob_match("*", "")


def test_question_mark_is_exactly_one_character():
    assert glob_match("w?.md", "w1.md")
    assert not glob_match("w?.md", "w.md")
    assert not glob_match("w?.md", "w10.md")


def test_dot_is_literal():
    assert not glob_match("a.txt", "abtxt")


def test_several_stars():
    assert glob_match("p*-w*-*.md", "p0-w1-shell.md")
    assert not glob_match("p*-w*-*.md", "p0-shell.md")
--- solution
def glob_match(pattern, name):
    if not pattern:
        return not name
    first, rest = pattern[0], pattern[1:]
    if first == "*":
        return glob_match(rest, name) or (bool(name) and glob_match(pattern, name[1:]))
    if not name:
        return False
    return (first == "?" or first == name[0]) and glob_match(rest, name[1:])
```

## 7. How the shell finds a program: `PATH`

When you type `python`, the shell looks through the folders in the `PATH` environment variable, **in order**, and runs the first match. `which python` (or `type python`) shows which one wins. Most "wrong version" problems (`python` is 3.9 but you installed 3.13, or `uv` isn't found) are `PATH` problems.

If the command contains a `/` (`./script.sh`, `/usr/bin/python3`), there's no search. The shell runs exactly that file. That's why you need `./` to run a script in the current folder: `.` usually isn't in `PATH`, on purpose.

```py-exercise
title: Rebuild `which`
hint: `path.split(":")` gives the folders, in order.
hint: Return the first `folder + "/" + command` that is in `executables`.
hint: Handle the `/` case first: if `command` contains a `/`, don't search at all.
Write `which(command, path, executables)`.

- `path` is a `PATH` string like `"/opt/homebrew/bin:/usr/bin:/bin"`.
- `executables` is a set of full paths of executable files that exist, like `{"/usr/bin/python3", "/bin/ls"}`.
- Return the full path the shell would run, or `None` if there's no match.
- If `command` contains a `/`, return it unchanged if it's in `executables`, else `None` (no `PATH` search).
- Skip empty entries in `path` (like the one in `"/usr/bin::/bin"`).
--- starter
def which(command, path, executables):
    ...
--- tests
EXECUTABLES = {"/opt/homebrew/bin/python3", "/usr/bin/python3", "/bin/ls", "/Users/me/tool"}


def test_first_folder_wins():
    assert which("python3", "/opt/homebrew/bin:/usr/bin", EXECUTABLES) == "/opt/homebrew/bin/python3"
    assert which("python3", "/usr/bin:/opt/homebrew/bin", EXECUTABLES) == "/usr/bin/python3"


def test_not_found():
    assert which("uv", "/usr/bin:/bin", EXECUTABLES) is None


def test_command_with_a_slash_is_not_searched():
    assert which("/Users/me/tool", "/usr/bin", EXECUTABLES) == "/Users/me/tool"
    assert which("./tool", "/Users/me", EXECUTABLES) is None


def test_empty_path_entries_are_skipped():
    assert which("ls", "/usr/bin::/bin", EXECUTABLES) == "/bin/ls"
--- solution
def which(command, path, executables):
    if "/" in command:
        return command if command in executables else None
    for folder in path.split(":"):
        candidate = f"{folder}/{command}"
        if folder and candidate in executables:
            return candidate
    return None
```

## 8. Finding things: `find`, `grep`, `xargs`

- `find . -name "*.py" -mtime -7` lists files by name, type, size or age. Quote the glob, so `find` sees it and not the shell.
- `grep -rn "TODO" src/` searches file *contents*. `rg` (ripgrep) does the same, faster, and respects `.gitignore`.
- `xargs` turns lines on stdin into **arguments**: `find . -name "*.log" | xargs rm`. Use `find … -print0 | xargs -0 …` so file names with spaces survive.

```quiz
Why does `find . -name "*.csv" | xargs wc -l` break on a file called `exam results.csv`, and what fixes it?
- [ ] `wc` can't count CSV files; use `cat`
- [x] `xargs` splits its input on spaces too, so it passes `./exam` and `results.csv`; use `find . -name "*.csv" -print0 | xargs -0 wc -l`
- [ ] `find` can't see files with spaces
- [ ] The glob must not be quoted
> `-print0` ends each name with a NUL byte, which can't appear in a file name, and `xargs -0` splits only on NUL. It's the same idea as quoting `"$1"`.
```

## Challenges

```challenge
title: A cheat sheet of 20 commands you actually use
This is the week's theory **Output**. Build it from your real history, not from a list on the internet.
- [ ] Run `history 1 | awk '{print $2}' | sort | uniq -c | sort -rn | head -20` (zsh). Explain each step of the pipeline to yourself
- [ ] Create `cheatsheet.md` in your notes with those commands, one line each: what it does, plus one flag you use with it
- [ ] Add 5 commands from this lesson you *should* use but don't yet (for example `cd -`, `ctrl-r`, `rg`, `!!`, `xargs -0`)
> If you want to keep it, add it to your dotfiles repo. A cheat sheet you wrote yourself sticks far better than a copied one.
```

```challenge
title: qb_stats.sh, a script for the question bank
Write a script that prints how many questions each subject has in `database/questions.csv` (columns: `id,subject,grade,question_text,answer`).
- [ ] Create `database/qb_stats.sh` with the shebang `#!/usr/bin/env bash` and `set -euo pipefail` at the top
- [ ] Take the CSV path as `$1`, defaulting to `questions.csv` next to the script: `csv="${1:-$(dirname "$0")/questions.csv}"`
- [ ] If the file doesn't exist (`[[ -f "$csv" ]]`), print an error to **stderr** (`>&2`) and `exit 1`
- [ ] Skip the header and count: `tail -n +2 "$csv" | cut -d, -f2 | sort | uniq -c | sort -rn`
- [ ] `chmod +x`, run it, then run it with a wrong path and check `echo $?` prints `1`
- [ ] Run `shellcheck database/qb_stats.sh` and fix every warning
> Why is `cut -d, -f2` safe here even though questions can contain commas? Because `subject` is the 2nd column, and the column before it (`id`) never contains a comma. `cut -f4` would break on a question with a comma in it. Real CSV parsing needs a real parser (Python's `csv`, or `duckdb`).
```

```challenge
title: This week's project track
From the [Phase 0 project track](../phases/00-setup.md), week 1:
- [ ] Finish the open CS50 SQL checkpoint: `inspect_database.py` with `ORDER BY table_name, ordinal_position`, decide on `subject_id NOT NULL`, drop the redundant `subject` column, and log it in `database/learning-progress.md`
- [ ] Create the public `quizlab` repo: `uv init`, `src/` layout, `.gitignore`, MIT license, and a README with the pitch from `capstone.md`. Make the first commit **from the terminal**
- [ ] Log this week's sessions in the tracker
```

## Recall questions

Answer these without notes on Sunday, and again next week:

1. What does `-rwxr-x---` mean, and what is it in octal?
2. What's the difference between `cmd > f 2>&1` and `cmd 2>&1 > f`?
3. Why must `sort` come before `uniq -c`?
4. What does exit code `0` mean, and what do `&&`, `||` and `set -euo pipefail` do with exit codes?
5. Why do you quote `"$1"` and use `find -print0 | xargs -0`?
6. How does the shell decide which `python` to run?
