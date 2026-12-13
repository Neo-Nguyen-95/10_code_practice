---
title: Bits, bytes and text — how a computer stores data
phase: 1
week: 1
minutes: 150
summary: Binary and hex, fixed-size integers and overflow, floats, ASCII/Unicode/UTF-8, what compiling C does, and why a Python int is a whole object.
---

## How to use this lesson

This week you go **under** your Python code for the first time. Everything in memory, on disk and on the network is bytes. Whether those bytes mean a number, a letter, a colour or an instruction depends only on how a program reads them. Once that clicks, a lot of later topics are less mysterious: why `0.1 + 0.2 != 0.3`, why an emoji is "4 bytes", why Postgres has `INT` and `BIGINT`, why Parquet files are small.

CS50x teaches this in C, which hides much less than Python. You do the problem sets in C on [cs50.dev](https://cs50.dev), and this lesson rebuilds the same ideas in Python.

Work in this order:

1. **Read and watch** the lectures below.
2. Do the **problem sets** in C and tick them off here.
3. Work through the **concept sections**. Each has quick checks, and most have a Python exercise.
4. Finish with the **challenges**: your notes (the week's Output) and the project task.

## Read and watch

[CS50x 2026](https://cs50.harvard.edu/x/):

| Week | What to focus on |
|---|---|
| [Week 1: C](https://cs50.harvard.edu/x/weeks/1/) | Source code vs machine code, the compiler, types (`int`, `float`, `char`, `long`), integer overflow and floating-point imprecision (near the end of the lecture). Shorts: *Data Types*, *Operators* |
| [Week 2: Arrays](https://cs50.harvard.edu/x/weeks/2/) | The four steps of compiling, arrays, strings as arrays of `char` ending in `\0`, ASCII values (`'A'` is 65), command-line arguments. Shorts: *Arrays*, *Command Line Arguments* |

> If you skipped [Week 0](https://cs50.harvard.edu/x/weeks/0/), watch the first part of its lecture: binary, ASCII, Unicode and RGB are explained there with light bulbs and are the base for this whole week.

## The material's own exercises

The plan asks for one problem set. Problem Set 1 is required. Problem Set 2 is the better one for this lesson's topic (characters are numbers), so do at least its first problem and one cipher too.

```challenge
title: CS50x Problem Set 1 (C)
On [cs50.dev](https://cs50.dev), following [Problem Set 1](https://cs50.harvard.edu/x/psets/1/). Run `check50` and `style50` on each before you tick it.
- [ ] Hello, World and Hello, It's Me
- [ ] Mario: [less comfortable](https://cs50.harvard.edu/x/psets/1/mario/less/) or [more comfortable](https://cs50.harvard.edu/x/psets/1/mario/more/)
- [ ] [Cash](https://cs50.harvard.edu/x/psets/1/cash/) (less comfortable) or [Credit](https://cs50.harvard.edu/x/psets/1/credit/) (more comfortable)
> Cash works in **cents**, an `int`, not dollars as a `float`. Section 4 below explains why. Credit is good practice for `%` and `/` on digits: the same trick as the base conversion exercise.
```

```challenge
title: CS50x Problem Set 2 (C)
From [Problem Set 2](https://cs50.harvard.edu/x/psets/2/):
- [ ] [Scrabble](https://cs50.harvard.edu/x/psets/2/scrabble/): use the fact that `'A'` to `'Z'` are consecutive numbers
- [ ] [Caesar](https://cs50.harvard.edu/x/psets/2/caesar/) (less comfortable) or [Substitution](https://cs50.harvard.edu/x/psets/2/substitution/) (more comfortable)
> Readability is the third problem in the set. It's worth doing if you have time, but it is about loops and counting, not data representation.
```

## 1. Bits and binary

A **bit** is 0 or 1. With *n* bits you can write 2ⁿ different patterns, so 8 bits (a **byte**) gives 256 patterns: the numbers 0 to 255. Binary works like decimal, only with powers of 2 instead of powers of 10:

```
  1   0   1   1      binary 1011
  8   4   2   1      place values
  8 + 0 + 2 + 1 = 11
```

To go from a number to binary, keep dividing by 2. The remainders, read backwards, are the bits: 11 → 5 r **1** → 2 r **1** → 1 r **0** → 0 r **1**, so `1011`.

```quiz
How many different values can 16 bits hold, and what is the largest unsigned one?
- [ ] 16 values; 15
- [ ] 256 values; 255
- [x] 65,536 values; 65,535
- [ ] 32,768 values; 32,767
> 2¹⁶ = 65,536 patterns, numbered 0 to 65,535. That's why a port number (16 bits in TCP) stops at 65535. You'll meet that again in the networking weeks.
```

## 2. Hexadecimal: binary for humans

Long binary strings are hard to read, so programmers group them in **4 bits**. Each group is one **hex** digit, 0–9 then A–F (10–15). One byte is always exactly two hex digits: `1111 1111` = `FF` = 255. You see hex in memory addresses (`0x7ffd5e8c`), colours (`#FF8000`), hashes (Git commit ids) and byte dumps. CS50 Week 4 uses it a lot, so get fluent now.

```quiz
The colour `#FF8000` is three bytes: red, green, blue. What are they in decimal?
- [ ] 15, 8, 0
- [x] 255, 128, 0
- [ ] 255, 80, 0
- [ ] 256, 128, 0
> `FF` = 15·16 + 15 = 255, `80` = 8·16 + 0 = 128, `00` = 0. Full red, half green, no blue: orange.
```

```py-exercise
title: Convert between bases by hand
check: no_magic_numbers
check: forbid int
check: forbid bin
check: forbid hex
check: forbid format
hint: A module-level string `DIGITS = "0123456789ABCDEF"` gives you the digit for each remainder, and `DIGITS.index(char)` gives the value of a digit.
hint: `to_base`: `number, remainder = divmod(number, base)` in a loop. The remainders come out last digit first, so reverse them at the end. Zero is a special case.
hint: `from_base`: start at 0, and for each character do `number = number * base + value_of(char)`. That's the same rule as reading decimal left to right.
Write two functions, for bases 2 to 16:

- `to_base(number, base)` returns the digits of a non-negative int as a string, with upper-case letters: `to_base(255, 16) == "FF"`.
- `from_base(text, base)` does the reverse, and accepts lower-case letters too: `from_base("ff", 16) == 255`.

Don't use `int()`, `bin()`, `hex()` or `format()`: the point is to do the division and multiplication yourself.
--- starter
def to_base(number, base):
    ...


def from_base(text, base):
    ...
--- tests
def test_binary():
    assert to_base(11, 2) == "1011"
    assert to_base(255, 2) == "11111111"
    assert from_base("1011", 2) == 11


def test_zero():
    assert to_base(0, 2) == "0"
    assert from_base("0", 16) == 0


def test_hex():
    assert to_base(255, 16) == "FF"
    assert to_base(4096, 16) == "1000"
    assert from_base("ff", 16) == 255
    assert from_base("FF8000", 16) == 16744448


def test_decimal_and_octal():
    assert to_base(42, 10) == "42"
    assert to_base(493, 8) == "755"


def test_round_trip():
    for base in (2, 8, 10, 16):
        for number in range(500):
            assert from_base(to_base(number, base), base) == number
--- solution
DIGITS = "0123456789ABCDEF"


def to_base(number, base):
    if number == 0:
        return "0"
    digits = []
    while number > 0:
        number, remainder = divmod(number, base)
        digits.append(DIGITS[remainder])
    return "".join(reversed(digits))


def from_base(text, base):
    number = 0
    for char in text.upper():
        number = number * base + DIGITS.index(char)
    return number
```

> `to_base(493, 8) == "755"`: the `chmod 755` from Phase 0 is octal, because each octal digit is exactly 3 bits, one `rwx` group.

## 3. Fixed-size integers and overflow

In C an `int` is usually **32 bits**. Negative numbers use **two's complement**: the top bit counts as −2³¹ instead of +2³¹. So an `int` holds −2,147,483,648 to 2,147,483,647. A `long` is 64 bits. When a result doesn't fit, the extra bits are simply lost, and the number **wraps around**.

| Bits (8-bit example) | Unsigned | Two's complement |
|---|---|---|
| `0000 0001` | 1 | 1 |
| `0111 1111` | 127 | 127 |
| `1000 0000` | 128 | −128 |
| `1111 1111` | 255 | −1 |

Python ints don't wrap: they grow as big as memory allows. But the 32/64-bit world is everywhere around Python: Postgres `INTEGER` is 32 bits (an `id` column can run out!), NumPy arrays use fixed-size ints, and so do file formats and network protocols.

```quiz
In C, `int x = 2147483647; x = x + 1;`. What happens? In Python, `x = 2147483647; x = x + 1`?
- [ ] Both give 2147483648
- [x] In C, signed overflow is *undefined behaviour*; in practice it usually wraps to −2147483648. Python gives 2147483648
- [ ] C gives an error at compile time; Python wraps
- [ ] Both wrap to −2147483648
> C's `int` has exactly 32 bits, so the result can't be stored. The standard calls it undefined behaviour, and real machines usually wrap. Python's `int` is an object that grows (section 6).
```

```py-exercise
title: Simulate a 32-bit int
check: no_magic_numbers
hint: There are 2³² patterns. Shifting a number into the range 0 … 2³²−1 is `% 2**32`.
hint: For the signed version, shift so that `INT_MIN` becomes 0, take the modulo, then shift back: `(number - INT_MIN) % RANGE + INT_MIN`.
hint: For the bits, take the number modulo 2³² (−1 becomes 4294967295, all ones) and write it in binary, padded with zeros to 32 characters. `bin(...)[2:]` and `.zfill(...)` are allowed here.
Write two functions that show what C does with a 32-bit `int`:

- `wrap_int32(number)` returns the value a C `int` would end up holding: any Python int wrapped into −2,147,483,648 … 2,147,483,647.
- `int32_bits(number)` returns the 32 bits of the two's complement pattern as a string of `0` and `1`.

Put the sizes in module-level constants (`BITS = 32` and what follows from it).
--- starter
def wrap_int32(number):
    ...


def int32_bits(number):
    ...
--- tests
def test_values_that_fit_stay_the_same():
    assert wrap_int32(0) == 0
    assert wrap_int32(-1) == -1
    assert wrap_int32(2147483647) == 2147483647


def test_overflow_wraps_to_the_most_negative():
    assert wrap_int32(2147483647 + 1) == -2147483648


def test_underflow_wraps_to_the_most_positive():
    assert wrap_int32(-2147483648 - 1) == 2147483647


def test_full_turn():
    assert wrap_int32(2**32) == 0
    assert wrap_int32(2**32 + 5) == 5


def test_bits():
    assert int32_bits(5) == "0" * 29 + "101"
    assert int32_bits(-1) == "1" * 32
    assert int32_bits(-2147483648) == "1" + "0" * 31
--- solution
BITS = 32
RANGE = 2 ** BITS
INT_MIN = -(2 ** (BITS - 1))


def wrap_int32(number):
    return (number - INT_MIN) % RANGE + INT_MIN


def int32_bits(number):
    return bin(number % RANGE)[2:].zfill(BITS)
```

## 4. Floating point: close, not exact

A `float` (Python's is a C `double`, 64 bits) stores a number as a binary fraction times a power of 2. Fractions like ½, ¼ and ⅛ are exact, but 0.1 is not. In binary it repeats forever, like ⅓ = 0.333… does in decimal, so the computer stores the nearest value it can.

```quiz
What does Python print for `0.1 + 0.2 == 0.3`, and what is the right way to handle money?
- [ ] `True`; floats are fine for money
- [x] `False` (the sum is `0.30000000000000004`); store money as whole cents in an `int`, or use `decimal.Decimal`
- [ ] `False`; always round to 2 decimals and it's exact
- [ ] An error; you can't add floats
> Neither 0.1 nor 0.2 is exact in binary, so their sum is a tiny bit off. That's why CS50's Cash asks for cents, and why Postgres has `NUMERIC` for prices. To compare floats, use `math.isclose(a, b)`.
```

## 5. Text: ASCII, Unicode and UTF-8

A character is stored as a number. **ASCII** (1960s) maps 128 characters to 0–127: `'A'` = 65, `'a'` = 97, `'0'` = 48. **Unicode** gives every character in every script a number, its **code point**, written `U+00E9` (é) or `U+1F600` (😀). There are more than a million possible code points, so they don't fit in one byte.

**UTF-8** is the way almost every file and web page turns code points into bytes. It uses 1 to 4 bytes:

| Code points | Bytes | Bit pattern (`x` = bits of the code point) |
|---|---|---|
| U+0000 … U+007F | 1 | `0xxxxxxx` (plain ASCII, unchanged) |
| U+0080 … U+07FF | 2 | `110xxxxx 10xxxxxx` |
| U+0800 … U+FFFF | 3 | `1110xxxx 10xxxxxx 10xxxxxx` |
| U+10000 … U+10FFFF | 4 | `11110xxx 10xxxxxx 10xxxxxx 10xxxxxx` |

The first byte says how many bytes follow, and every follow-up byte starts with `10`. So a program can always find where a character starts.

In Python 3, `str` is a sequence of **code points**, and `bytes` is a sequence of **bytes**. `.encode("utf-8")` and `.decode("utf-8")` convert between the two.

```quiz
What are `len("café")` and `len("café".encode("utf-8"))`?
- [ ] 4 and 4
- [x] 4 and 5
- [ ] 5 and 5
- [ ] 4 and 8
> `len` of a `str` counts code points (c, a, f, é). In UTF-8, é (U+00E9) needs 2 bytes, so the bytes are 5. Database column limits, API payload sizes and file sizes count bytes, not characters.
```

```quiz
A CSV opens with names like `JosÃ©` instead of `José`. What happened?
- [ ] The file is corrupted
- [x] UTF-8 bytes were decoded as a one-byte encoding (Latin-1 / Windows-1252), so each byte of `é` became its own character
- [ ] The font is missing the letter
- [ ] Python can't read accented letters
> `é` is the two bytes `C3 A9` in UTF-8. Read as Latin-1, `C3` is `Ã` and `A9` is `©`. This is called *mojibake*. The fix is to decode with the right encoding: `open(path, encoding="utf-8")`. Always pass `encoding=` when you open text files.
```

```py-exercise
title: A UTF-8 encoder for one code point
check: forbid encode
hint: First decide how many bytes you need by comparing the code point with `0x80`, `0x800` and `0x10000`.
hint: `code_point >> 6` drops the lowest 6 bits; `code_point & 0x3F` keeps only the lowest 6 bits (`0x3F` = `0b111111`).
hint: A continuation byte is `0x80 | six_bits`. The first byte of a 2-byte character is `0xC0 | (code_point >> 6)`; for 3 bytes it starts with `0xE0`, for 4 bytes with `0xF0`.
Write `utf8_encode(code_point)` that returns the UTF-8 `bytes` for one code point (an int from 0 to 0x10FFFF), using the table above. `bytes([0xC3, 0xA9])` builds a bytes object from numbers.

Don't call `.encode()`: the tests use it to check your answer.
--- starter
def utf8_encode(code_point):
    ...
--- tests
def test_ascii_is_one_byte():
    assert utf8_encode(0x41) == b"A"
    assert utf8_encode(0x7F) == b"\x7f"


def test_two_bytes():
    assert utf8_encode(0xE9) == bytes([0xC3, 0xA9])


def test_three_bytes_euro_sign():
    assert utf8_encode(0x20AC) == bytes([0xE2, 0x82, 0xAC])


def test_four_bytes_emoji():
    assert utf8_encode(0x1F600) == bytes([0xF0, 0x9F, 0x98, 0x80])


def test_every_boundary_matches_python():
    for code_point in (0, 0x7F, 0x80, 0x7FF, 0x800, 0xFFFF, 0x10000, 0x10FFFF, 0x4E2D, 0x1EA1):
        assert utf8_encode(code_point) == chr(code_point).encode("utf-8"), hex(code_point)
--- solution
SIX_BITS = 0x3F
CONTINUATION = 0x80


def utf8_encode(code_point):
    if code_point < 0x80:
        return bytes([code_point])
    if code_point < 0x800:
        return bytes([0xC0 | code_point >> 6, CONTINUATION | code_point & SIX_BITS])
    if code_point < 0x10000:
        return bytes([0xE0 | code_point >> 12,
                      CONTINUATION | (code_point >> 6) & SIX_BITS,
                      CONTINUATION | code_point & SIX_BITS])
    return bytes([0xF0 | code_point >> 18,
                  CONTINUATION | (code_point >> 12) & SIX_BITS,
                  CONTINUATION | (code_point >> 6) & SIX_BITS,
                  CONTINUATION | code_point & SIX_BITS])
```

## 6. Strings in C, and characters as numbers

In C a string is just an **array of `char`** with a `\0` byte (value 0) at the end. Nothing stores the length: `strlen` walks the array until it finds the `\0`. Because a `char` is a small number, you can do arithmetic on letters: `'A' + 1` is `'B'`. That is the whole trick behind Caesar.

```quiz
How many bytes does the C string `"HI!"` take in memory?
- [ ] 3
- [x] 4
- [ ] 6
- [ ] 8
> `H`, `I`, `!` and the terminating `\0`. Forget room for the `\0` and you write past the end of the array: the start of a classic C bug, the buffer overflow (next week).
```

```py-exercise
title: Caesar's cipher with ord and chr
check: no_magic_numbers
hint: `ord("A")` is 65 and `chr(66)` is `"B"`. Work out the letter's position 0–25 from `ord("A")` or `ord("a")`, add the key, wrap with `% 26`, and turn it back into a character.
hint: Only shift ASCII letters: `char.isascii() and char.isalpha()`. Everything else (spaces, punctuation, `é`) stays as it is.
hint: A helper `shift_letter(char, key)` keeps `caesar` to one line.
Write `caesar(text, key)` the way CS50's Caesar works, in Python:

- Shift each ASCII letter `key` places along the alphabet, wrapping from Z to A. Keep upper and lower case.
- Leave every other character unchanged.
- `key` can be larger than 26 or negative (a negative key decrypts).
--- starter
def caesar(text, key):
    ...
--- tests
def test_shift_by_one():
    assert caesar("HELLO", 1) == "IFMMP"


def test_keeps_case_and_punctuation():
    assert caesar("Hello, world!", 13) == "Uryyb, jbeyq!"


def test_wraps_around():
    assert caesar("xyz", 3) == "abc"
    assert caesar("abc", 27) == "bcd"


def test_negative_key_decrypts():
    secret = caesar("Meet at noon", 5)
    assert caesar(secret, -5) == "Meet at noon"


def test_non_ascii_letters_stay():
    assert caesar("café", 1) == "dbgé"
--- solution
ALPHABET_SIZE = 26


def caesar(text, key):
    return "".join(shift_letter(char, key) for char in text)


def shift_letter(char, key):
    if not (char.isascii() and char.isalpha()):
        return char
    first = ord("A") if char.isupper() else ord("a")
    return chr((ord(char) - first + key) % ALPHABET_SIZE + first)
```

## 7. Compiling C, and what Python does instead

`make hello` (really `clang`) turns `hello.c` into machine code in four steps:

1. **Preprocessing**: copies in the `#include` headers and replaces `#define`s.
2. **Compiling**: turns C into assembly for your CPU.
3. **Assembling**: turns assembly into machine code (0s and 1s).
4. **Linking**: joins your machine code with library code, like `cs50.c` or the C standard library, into one program.

Python also compiles, but to **bytecode** for a virtual machine, not to machine code. `python script.py` compiles the file to bytecode (cached as `.pyc` in `__pycache__`), and the interpreter runs that bytecode one instruction at a time. Run `python -c "import dis; dis.dis(lambda x: x + 1)"` to see it.

```quiz
`clang hello.c` fails with `undefined reference to 'get_string'`, but there's no syntax error. Which step failed?
- [ ] Preprocessing
- [ ] Compiling
- [ ] Assembling
- [x] Linking
> The header (`cs50.h`) told the compiler that `get_string` *exists*, so compiling worked. The linker then couldn't find its machine code, because the library wasn't linked (`-lcs50`). `make` on cs50.dev adds the flag for you.
```

```quiz
Which statement about Python is true?
- [ ] Python reads your source text line by line every time and never compiles it
- [x] CPython compiles source to bytecode, then its interpreter loop runs the bytecode
- [ ] Python compiles to machine code like C, so the speed is the same
- [ ] `.pyc` files are machine code for your CPU
> The extra layer (an interpreter running bytecode, and every value being an object) is the main reason pure Python is slower than C. Libraries like NumPy are fast because their loops are compiled C.
```

## 8. Why a Python int is an object

In C, an `int` is 4 bytes holding the number, nothing more. In Python, **every value is an object** on the heap. Even `1` has a header with a reference count (for memory management, next week), a pointer to its type, and a size, then the digits.

```python
>>> import sys
>>> sys.getsizeof(1)
28
>>> sys.getsizeof(2**100)
40
>>> sys.getsizeof(1.0)
24
```

(64-bit CPython 3.13. Other versions differ by a few bytes.)

```quiz
Why does `sys.getsizeof(1)` return 28 and not 4?
- [ ] Python stores every number as text
- [x] The number is an object: about 24 bytes of header (reference count, type pointer, size) plus the digits
- [ ] Python always uses 64-bit numbers, and 64 bits is 28 bytes
- [ ] It includes the memory of the whole interpreter
> The header is why a list of a million Python ints takes about 36 MB (28 per int plus an 8-byte pointer in the list), while a NumPy `int32` array of the same size takes 4 MB. It's also why Python ints never overflow: the object just grows (`2**100` takes 40 bytes).
```

## Challenges

```challenge
title: Notes on data representation
This is the week's theory **Output**. Write it in your own words in your notes (about one page), without copying from the lecture.
- [ ] Bits and bytes; binary and hex, with one worked conversion each way
- [ ] Two's complement and overflow: what happens in C, what happens in Python, and one place it matters for you (a Postgres `INTEGER` id column)
- [ ] ASCII vs Unicode vs UTF-8, with the `len("café")` example
- [ ] Why Python ints are objects, with your own `sys.getsizeof` output
> Explaining it in writing shows you where your understanding has gaps. Those gaps are good questions for the tutor.
```

```challenge
title: This week's project track
From the [Phase 1 project track](../phases/01-cs-foundations.md), week 1, in the `quizlab` repo:
- [ ] `src/quizlab/domain.py` with `@dataclass` models `Subject` and `Question`, fully type-hinted
- [ ] A loader that reads `questions.csv` into `Question` objects. Open the file with `encoding="utf-8"` (section 5)
- [ ] Add `mypy` as a dev dependency (`uv add --dev mypy`) and get `uv run mypy src` clean
- [ ] Commit from the terminal
```

```challenge
title: DSA thread and logging
- [ ] 2 [NeetCode 150](https://neetcode.io/practice) problems from *Arrays & Hashing*, saved in `python/` using your practice loop
- [ ] Log this week's study sessions in the tracker
```

## Recall questions

Answer these without notes on Sunday, and again next week:

1. Convert 200 to binary and to hex, by hand.
2. What range does a 32-bit signed int hold, and what happens in C and in Python when you go past it?
3. Why is `0.1 + 0.2 != 0.3`, and how do you store money?
4. What's the difference between a code point and its UTF-8 bytes? How many bytes does `é` take?
5. Name the four steps of compiling C. Which one fails with "undefined reference"?
6. Why does `sys.getsizeof(1)` return 28?
