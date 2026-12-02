"""Capture an approved public reference through urlscan.io; never fetch the bank directly."""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv
from smishguard_next import ROOT
from smishguard_next.references import ReferenceStore, reference_status
from smishguard_next.screening import remote_scan


def capture_reference(brand, *, consent=False, api_key=None):
    registry = ROOT / 'fixtures/references.json'
    store = ReferenceStore(registry)
    reference = store.lookup(brand)
    if reference_status(reference) != 'verified' or not reference.get('login_url'):
        raise ValueError('An independently verified, current reference URL is required. Synthetic references cannot be captured.')
    if not consent:
        raise ValueError('Use --consent to submit the configured public reference URL to urlscan.io.')
    scan = remote_scan(reference['login_url'], consent=True, visibility='private', api_key=api_key)
    capture = scan.get('capture', {})
    if scan.get('status') != 'success' or capture.get('status') != 'success':
        return {'status': 'unavailable', 'brand': reference['brand'], 'scan_status': scan.get('status'),
                'message': scan.get('message') or capture.get('message') or 'No reference HTML captured.'}
    host = (urlsplit(scan.get('final_url') or '').hostname or '').lower().rstrip('.')
    if not any(host == d or host.endswith('.' + d) for d in reference['domains']):
        return {'status': 'blocked', 'brand': reference['brand'],
                'message': 'Reference redirected outside the configured domains. Verify ownership independently before changing the registry.'}
    html = capture.get('html')
    if not isinstance(html, str) or len(html.encode('utf-8')) > 2 * 1024 * 1024:
        raise ValueError('Reference HTML is missing or too large')
    name = re.sub(r'[^a-z0-9]+', '_', reference['brand'].lower()).strip('_')
    relative = f'references/{name}.html'
    snapshot = ROOT / 'fixtures' / relative
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    snapshot.write_text(html, encoding='utf-8')
    document = json.loads(registry.read_text(encoding='utf-8'))
    timestamp = datetime.now(timezone.utc).isoformat()
    for item in document['references']:
        if item['brand'] == reference['brand']:
            item.update(reference_html_path=relative, snapshot_captured_at=timestamp,
                        snapshot_sha256=hashlib.sha256(html.encode('utf-8')).hexdigest(),
                        snapshot_final_url=scan.get('final_url'),
                        snapshot_scan_id=scan.get('scan_id'))
    temporary = registry.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(document, indent=2) + '\n', encoding='utf-8')
    temporary.replace(registry)
    return {'status': 'saved', 'brand': reference['brand'], 'snapshot': str(snapshot),
            'message': 'Public page capture saved. This does not verify every script or authentication provider.'}


def main():
    load_dotenv(ROOT / '.env', override=False)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--brand', required=True)
    parser.add_argument('--consent', action='store_true')
    args = parser.parse_args()
    print(json.dumps(capture_reference(args.brand, consent=args.consent), indent=2))


if __name__ == '__main__':
    main()
