"""Lightweight validation of translator output (stdlib only, no model).

An output is INVALID (check() returns a reason) when:
1. wrong main script: he needs >= 60% Hebrew letters; fr/en need >= 80% Latin letters,
   and French vs English is told apart by counting common function words;
2. foreign script: any Arabic, CJK, Hangul or Cyrillic character, or any Hebrew
   character in fr/en output (Latin is allowed in Hebrew: acronyms, kept noise words);
3. leaked tags such as <system-reminder>;
4. meta or refusal text in the target language ("here is the translation",
   "I won't translate"...). None of the source texts contain these phrases.
Plain <br> line breaks are not treated as invalid.
"""
import re

FR = set("le la les un une des du de d l et est sont que qui pour dans sur avec nous "
         "vous ce cette ces en par pas ne au aux son sa ses leur leurs plus tout être "
         "été ou mais comme notre nos".split())
EN = set("the a an and of to is are in that for with we this these on by our not from "
         "as be it its or but their which have has was were at".split())
WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
FOREIGN = re.compile(r"[Ѐ-ӿ؀-ۿݐ-ݿࢠ-ࣿﭐ-﷿"
                     r"ﹰ-﻿぀-ヿ㐀-䶿一-鿿가-힯]")
HEBREW = re.compile(r"[֐-׿]")
TAGS = re.compile(r"</?\s*(system-reminder|system|thinking|instructions?)\b", re.I)
META = {
    "en": ["translat", "here is the", "here's the", "i can't", "i cannot", "i won't",
           "i will not"],
    "fr": ["tradu", "voici la", "je ne peux", "je ne vais pas"],
    "he": ["תרגום", "לתרגם", "אתרגם", "תרגמתי", "מתרגם"],
}


def _script_share(text):
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0, 0.0
    heb = sum("֐" <= c <= "׿" for c in letters)
    lat = sum(c.isascii() or "À" <= c <= "ɏ" for c in letters)
    return heb / len(letters), lat / len(letters)


def check(text, lang):
    """Return None if `text` is a valid `lang` (fr|he|en) translation, else a reason."""
    heb, lat = _script_share(text)
    if lang == "he":
        if heb < 0.6:
            return f"expected Hebrew, Hebrew letters only {heb:.0%}"
    elif lat < 0.8:
        return f"expected {lang}, Latin letters only {lat:.0%} (Hebrew {heb:.0%})"
    if m := FOREIGN.search(text):
        return f"foreign script character {m.group()!r} in {lang} output"
    if lang != "he" and (m := HEBREW.search(text)):
        return f"Hebrew character {m.group()!r} in {lang} output"
    if m := TAGS.search(text):
        return f"leaked tag {m.group()!r} in {lang} output"
    low = text.lower()
    if hit := next((p for p in META[lang] if p in low), None):
        return f"meta/refusal text {hit!r} in {lang} output"
    if lang == "he":
        return None
    words = [w.lower() for w in WORD.findall(text.replace("’", "'"))]
    fr, en = sum(w in FR for w in words), sum(w in EN for w in words)
    if fr == en:
        return f"cannot tell French from English (fr={fr}, en={en} function words)"
    got = "fr" if fr > en else "en"
    return None if got == lang else f"expected {lang}, looks like {got} (fr={fr}, en={en})"
