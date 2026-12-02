"""Run a local or AI analysis without the web interface."""
import argparse
import json
from pathlib import Path

from .service import create_service


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sender", default="UNKNOWN-SENDER")
    parser.add_argument("--text")
    parser.add_argument("--brand")
    parser.add_argument("--mode", choices=["offline", "ai", "demo"], default="offline")
    parser.add_argument("--ai-consent", action="store_true", help="Share the message and bounded prior context with OpenAI")
    parser.add_argument("--live-scan", action="store_true")
    parser.add_argument("--scan-consent", action="store_true", help="Share complete URLs with urlscan.io")
    parser.add_argument("--visibility", choices=["private", "unlisted"], default="private")
    parser.add_argument("--db", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    service = create_service(args.db)
    if args.mode == "demo":
        service.load_demo_history()
        args.sender = "DEMO-BANK"
        args.brand = "DemoBank"
        args.text = args.text or "Your KYC is incomplete. Complete verification immediately at https://bank-verify.example.invalid/login"
    if not args.text:
        parser.error("--text is required except in demo mode")
    result = service.analyze(args.sender, args.text, claimed_brand=args.brand, mode=args.mode,
                             ai_consent=args.ai_consent, scan_consent=args.scan_consent,
                             live_scan=args.live_scan, visibility=args.visibility)
    content = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(content + "\n", encoding="utf-8")
    print(content)


if __name__ == "__main__":
    main()
