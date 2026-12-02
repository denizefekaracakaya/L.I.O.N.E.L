"""`python -m lionel <command>`. One command today: `chat` (lionel.console)."""
from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help"):
        print("usage: python -m lionel chat [--model NAME] [--ctx N] [--no-tools]")
        return 0
    if args[0] == "chat":
        from lionel.console import main as chat_main
        return chat_main(args[1:])
    print(f"unknown command {args[0]!r}; try: python -m lionel chat", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
