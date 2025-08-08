from __future__ import annotations

import argparse
import sys

from .loop import run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="poetry-agent",
        description="Haiku Perfectionist: local self-correcting haiku generator using Ollama",
    )
    parser.add_argument("--theme", required=True, help="Haiku theme, e.g., 'first snowfall'")
    parser.add_argument("--model", default="gemma:2b-instruct", help="Ollama model name")
    parser.add_argument("--max-iters", type=int, default=6, help="Maximum iterations (default: 6)")
    parser.add_argument("--temperature", type=float, default=0.3, help="Sampling temperature (default: 0.3)")
    parser.add_argument("--verbose", action="store_true", help="Verbose iteration logs")
    parser.add_argument("--json", dest="json_stdout", action="store_true", help="Also print a compact JSON summary to stdout")
    parser.add_argument("--out-dir", default="./runs", help="Output directory for JSON run logs")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    exit_code = run(
        theme=args.theme,
        model=args.model,
        max_iters=args.max_iters,
        temperature=args.temperature,
        verbose=args.verbose,
        out_dir=args.out_dir,
        json_stdout=args.json_stdout,
    )
    return exit_code


if __name__ == "__main__":
    sys.exit(main()) 