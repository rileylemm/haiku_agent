from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from .ollama_client import generate, OllamaError
from .prompts import GEN_SYSTEM, CRIT_SYSTEM, format_gen_user, format_crit_user
from .validators import validate_all, count_syllables
from .store import save_run


@dataclass
class RunParams:
    theme: str
    model: str
    max_iters: int
    temperature: float
    verbose: bool
    out_dir: str
    json_stdout: bool


def _extract_haiku_from_text(text: str) -> tuple[str, str]:
    """Extract a 3-line poem from the model output.

    Returns (poem, critique_text). If the text already looks like just 3 lines,
    critique_text will be empty.
    """
    lines = [ln.rstrip() for ln in text.splitlines()]
    non_empty = [ln for ln in lines if ln.strip()]

    # If it's exactly 3 non-empty lines, treat as the poem
    if len(non_empty) == 3:
        return "\n".join(non_empty), ""

    # Otherwise, take the last 3 non-empty lines as the poem; earlier lines are critique
    if len(non_empty) >= 3:
        poem_lines = non_empty[-3:]
        critique_lines = non_empty[:-3]
        return "\n".join(poem_lines), "\n".join(critique_lines).strip()

    # Fallback: return everything as a single line
    return text.strip(), ""


def run(
    theme: str,
    model: str,
    max_iters: int,
    temperature: float,
    verbose: bool,
    out_dir: str,
    json_stdout: bool,
) -> int:
    """Run the generate→validate→critique→revise loop.

    Returns a process exit code (0 on success, 1 on failure).
    """
    started = datetime.utcnow()

    attempts: list[dict[str, Any]] = []
    current_poem: str | None = None
    critique_text: str | None = None

    # First generation
    try:
        text = generate(model=model, system=GEN_SYSTEM, user=format_gen_user(theme), temperature=temperature)
    except OllamaError as e:
        if verbose:
            print(f"[error] {e}")
        # Save a log noting the failure
        ended = datetime.utcnow()
        save_run(
            out_dir=out_dir,
            theme=theme,
            model=model,
            params={
                "max_iters": max_iters,
                "temperature": temperature,
                "verbose": verbose,
            },
            attempts=attempts,
            final_poem=None,
            success=False,
            started_at=started,
            ended_at=ended,
        )
        return 1

    current_poem, _ = _extract_haiku_from_text(text)

    for i in range(1, max_iters + 1):
        lines = [ln for ln in current_poem.splitlines() if ln.strip()]
        counts = [count_syllables(ln) for ln in lines]
        failures = validate_all(current_poem, theme)
        if not failures:
            # Success!
            ended = datetime.utcnow()
            attempts.append({
                "iteration": i,
                "poem": current_poem,
                "failed_rules": [],
                "syllables": counts,
                "critique": critique_text or "",
            })

            fpath = save_run(
                out_dir=out_dir,
                theme=theme,
                model=model,
                params={
                    "max_iters": max_iters,
                    "temperature": temperature,
                    "verbose": verbose,
                },
                attempts=attempts,
                final_poem=current_poem,
                success=True,
                started_at=started,
                ended_at=ended,
            )

            # Print outputs
            print(current_poem)
            if json_stdout:
                summary = {
                    "success": True,
                    "theme": theme,
                    "model": model,
                    "attempts": len(attempts),
                    "out_file": str(fpath),
                }
                import json as _json
                print(_json.dumps(summary, ensure_ascii=False))
            return 0

        # Record the failed attempt
        if verbose:
            print(f"[iter {i}] validation failed: {', '.join(failures)}")

        attempts.append({
            "iteration": i,
            "poem": current_poem,
            "failed_rules": failures,
            "syllables": counts,
            "critique": critique_text or "",
        })

        # Prepare critique/revision prompt
        try:
            crit_text = generate(
                model=model,
                system=CRIT_SYSTEM,
                user=format_crit_user(current_poem, failures, counts),
                temperature=max(0.1, temperature - 0.1),
            )
        except OllamaError as e:
            if verbose:
                print(f"[error] {e}")
            ended = datetime.utcnow()
            save_run(
                out_dir=out_dir,
                theme=theme,
                model=model,
                params={
                    "max_iters": max_iters,
                    "temperature": temperature,
                    "verbose": verbose,
                },
                attempts=attempts,
                final_poem=None,
                success=False,
                started_at=started,
                ended_at=ended,
            )
            return 1

        new_poem, crit_section = _extract_haiku_from_text(crit_text)
        critique_text = crit_section
        current_poem = new_poem

    # If we exhausted iterations without success
    ended = datetime.utcnow()
    fpath = save_run(
        out_dir=out_dir,
        theme=theme,
        model=model,
        params={
            "max_iters": max_iters,
            "temperature": temperature,
            "verbose": verbose,
        },
        attempts=attempts,
        final_poem=current_poem,
        success=False,
        started_at=started,
        ended_at=ended,
    )

    if verbose:
        print("No valid haiku after max iterations.")
    if json_stdout:
        import json as _json
        print(_json.dumps({
            "success": False,
            "theme": theme,
            "model": model,
            "attempts": len(attempts),
            "out_file": str(fpath),
            "reason": "Validation failed after max iterations",
        }))

    return 1 