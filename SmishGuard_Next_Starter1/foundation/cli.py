"""Run: python -m smishguard.cli --demo, or --text 'your message'."""
import argparse
import json
from pathlib import Path
from .service import analyze_message, DEMO_URL


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text")
    group.add_argument("--demo", action="store_true")
    parser.add_argument("--mode", choices=["offline", "demo", "remote"], default="offline")
    parser.add_argument("--consent", action="store_true", help="Approve sharing full URLs with urlscan.io")
    parser.add_argument("--visibility", choices=["unlisted", "private"], default="unlisted")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        text = f"Your account is suspended. Verify immediately: {DEMO_URL}" if args.demo else args.text
        result = analyze_message(text, mode="demo" if args.demo else args.mode,
                                 consent=args.consent, visibility=args.visibility)
        output = json.dumps(result, ensure_ascii=False, indent=2)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(output + "\n", encoding="utf-8")
        print(output)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"SmishGuard: {exc}\n")


if __name__ == "__main__":
    main()
