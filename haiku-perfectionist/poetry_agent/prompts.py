from __future__ import annotations

GEN_SYSTEM = "You are a careful haiku poet. Follow constraints exactly."

SEASONAL_WORDS = (
    "snow, frost, icicle, blizzard, sleet, "
    "blossom, thaw, bud, cherry, sprout, "
    "cicada, humid, monsoon, sunflower, heatwave, "
    "harvest, maple, dusk, crimson, fog"
)

# Few-shot exemplars to steer strict formatting
EXAMPLES = (
    "Example A:\n"
    "thin frost on the pond\n"
    "sparrows stitch the pale sunrise\n"
    "boots creak on hard ground\n\n"
    "Example B:\n"
    "cherry petals fall\n"
    "footsteps braid the temple path\n"
    "incense warms the dusk\n\n"
)

GEN_USER_TEMPLATE = (
    "Write a haiku on the theme: \"{theme}\"\n\n"
    "Rules:\n"
    "1) Exactly 3 lines. Output ONLY the three haiku lines.\n"
    "2) Syllables strictly 5-7-5 (per line): [5], [7], [5]. Count while writing.\n"
    "3) Include ONE EXACT seasonal word from this list: {seasonal_words}.\n"
    "4) Use concrete imagery; avoid abstractions.\n"
    "5) Prefer short, simple words; avoid hyphenations and contractions.\n\n"
    "Follow these examples of correct format (do not copy):\n{examples}"
    "Now produce your haiku. Output ONLY the three haiku lines.\n"
)

CRIT_SYSTEM = "You are a strict poetry editor."

CRIT_USER_TEMPLATE = (
    "Here is a haiku attempt:\n\n"
    "{poem}\n\n"
    "These rules failed:\n"
    "{failed_rules}\n\n"
    "Detected line syllable counts: {counts}\n"
    "Use ONE EXACT seasonal word from this list: {seasonal_words}.\n"
    "Briefly explain what to change, then output ONLY a corrected haiku (3 lines).\n"
)


def format_gen_user(theme: str) -> str:
    """Format the generation user prompt."""
    return GEN_USER_TEMPLATE.format(theme=theme, seasonal_words=SEASONAL_WORDS, examples=EXAMPLES)


def format_crit_user(poem: str, failed_rules: list[str], counts: list[int]) -> str:
    """Format the critique/revision user prompt."""
    failed_list = "\n".join(f"- {msg}" for msg in failed_rules)
    counts_str = "/".join(str(c) for c in counts) if counts else "?/?/?"
    return CRIT_USER_TEMPLATE.format(
        poem=poem,
        failed_rules=failed_list,
        counts=counts_str,
        seasonal_words=SEASONAL_WORDS,
    ) 