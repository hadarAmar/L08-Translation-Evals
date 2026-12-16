# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Inject controlled noise into text.

char_noise: corrupt a fraction of letters (keyboard typo, deletion, or swap).
word_noise: replace a fraction of words with random unrelated English words.

Usage: uv run noise.py FILE --type char|word --level 0.2 --seed 42
"""
import argparse
import random
import re
import sys

KEYBOARD_ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]


def _build_neighbours():
    """Map each lowercase letter to its adjacent keys on a QWERTY keyboard."""
    pos = {c: (r, i) for r, row in enumerate(KEYBOARD_ROWS) for i, c in enumerate(row)}
    neighbours = {}
    for c, (r, i) in pos.items():
        near = []
        for dr in (-1, 0, 1):
            for di in (-1, 0, 1):
                if dr == 0 and di == 0:
                    continue
                rr, ii = r + dr, i + di
                if 0 <= rr < len(KEYBOARD_ROWS) and 0 <= ii < len(KEYBOARD_ROWS[rr]):
                    near.append(KEYBOARD_ROWS[rr][ii])
        neighbours[c] = near
    return neighbours


NEIGHBOURS = _build_neighbours()

RANDOM_WORDS = [
    "banana", "spaceship", "violin", "penguin", "volcano", "umbrella", "pancake",
    "giraffe", "trumpet", "cactus", "lighthouse", "marshmallow", "kangaroo",
    "saxophone", "avocado", "tornado", "hamster", "lantern", "pineapple", "glacier",
    "octopus", "bicycle", "dragonfly", "harmonica", "waffle", "zeppelin", "meadow",
    "pumpkin", "carousel", "walrus", "teapot", "comet", "jellyfish", "accordion",
    "sandcastle", "broccoli", "flamingo", "igloo", "noodle", "telescope",
]

WORD_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")


def _match_case(src, char):
    return char.upper() if src.isupper() else char


def char_noise(text, level, seed):
    """Corrupt round(level * n_letters) letters. Non-letters are never touched."""
    if not 0 <= level <= 1:
        raise ValueError("level must be between 0 and 1")
    rng = random.Random(seed)
    chars = list(text)
    letter_idx = [i for i, c in enumerate(chars) if c.isalpha() and c.lower() in NEIGHBOURS]
    k = round(level * len(letter_idx))
    targets = set(rng.sample(letter_idx, k))

    out = []
    i = 0
    while i < len(chars):
        c = chars[i]
        if i not in targets:
            out.append(c)
            i += 1
            continue
        op = rng.choice(("replace", "delete", "swap"))
        nxt = chars[i + 1] if i + 1 < len(chars) else ""
        if op == "swap" and not nxt.isalpha():
            op = "replace"  # nothing to swap with inside the word: fall back
        if op == "replace":
            out.append(_match_case(c, rng.choice(NEIGHBOURS[c.lower()])))
            i += 1
        elif op == "delete":
            i += 1
        else:  # swap with the next letter; both positions are consumed
            out.append(nxt)
            out.append(c)
            i += 2
    return "".join(out)


def word_noise(text, level, seed):
    """Replace round(level * n_words) words. Numbers and punctuation are kept."""
    if not 0 <= level <= 1:
        raise ValueError("level must be between 0 and 1")
    rng = random.Random(seed)
    matches = list(WORD_RE.finditer(text))
    k = round(level * len(matches))
    targets = set(rng.sample(range(len(matches)), k))

    out = []
    last = 0
    for n, m in enumerate(matches):
        out.append(text[last:m.start()])
        word = m.group()
        if n in targets:
            choices = [w for w in RANDOM_WORDS if w != word.lower()]
            new = rng.choice(choices)
            if word.isupper() and len(word) > 1:
                new = new.upper()
            elif word[0].isupper():
                new = new.capitalize()
            out.append(new)
        else:
            out.append(word)
        last = m.end()
    out.append(text[last:])
    return "".join(out)


def main(argv=None):
    p = argparse.ArgumentParser(description="Add character- or word-level noise to a text file.")
    p.add_argument("file", help="input text file")
    p.add_argument("--type", choices=("char", "word"), required=True)
    p.add_argument("--level", type=float, default=0.2, help="fraction to corrupt, 0-1 (default 0.2)")
    p.add_argument("--seed", type=int, default=42, help="random seed (default 42)")
    args = p.parse_args(argv)

    if not 0 <= args.level <= 1:
        p.error("--level must be between 0 and 1")
    with open(args.file, encoding="utf-8") as f:
        text = f.read()
    fn = char_noise if args.type == "char" else word_noise
    sys.stdout.write(fn(text, args.level, args.seed))


if __name__ == "__main__":
    main()
