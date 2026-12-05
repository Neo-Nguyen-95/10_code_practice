---
title: Clean code
section: clean-code
chapter: 1
minutes: 15
draft: true
summary: Why clean code matters, what "clean" means, and the Boy Scout Rule. Read this first.
---

## Key ideas

- **Code will always be with us.** Requirements will always need to be written precisely enough for a machine to run, and that *is* code, whoever or whatever writes it.
- **Bad code slows everyone down.** A mess makes every change slower, then teams add people, who add more mess. Productivity drops toward zero. "We'll clean it up later" usually means never (*LeBlanc's law*).
- **It's your job to defend the code.** Managers defend the schedule. Programmers must defend quality, the same way a doctor won't skip washing hands because the patient is in a hurry. **The only way to go fast is to go well.**
- **What is clean code?** Different experts, one theme. It reads like well-written prose, does one thing well, has no duplication, has tests, and it *looks like someone cared*.
- **We are authors.** Code is read far more than it is written (often >10:1), so making it easy to read makes it easier to write.
- **The Boy Scout Rule:** *leave the code a little cleaner than you found it.* Rename one variable, split one long function, delete one dead comment, every time you touch a file.

## In Python

- The [Zen of Python](https://peps.python.org/pep-0020/) (`import this`) says much of the same: *Readability counts. Simple is better than complex. Explicit is better than implicit.*
- **PEP 8** is the shared style guide, so readers don't have to adjust to each author.
- A tool like **ruff** (`ruff check`, `ruff format`) makes the easy rules automatic, which leaves you free for the hard ones: names, function size and design.

## Try it

Open a file you wrote a month ago. Can you understand each function in under a minute? Apply the Boy Scout Rule to one thing.
