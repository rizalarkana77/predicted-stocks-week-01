#!/usr/bin/env python3
"""Sandbox entrypoint for predicted-stocks-week-01.

The make.fun sandbox runs this file network-isolated, twice, and
scores only /output/PREDICTED.json: the bind-by-receipt file that
ties our fresh predicted.gg agent to this entry. Live paper trading
happens on our own infrastructure (see bot.py) against
https://api.predicted.gg across five NYSE sessions; nothing else
written here is scored, so this program does exactly one
deterministic thing: verify the bind file, then copy it byte for
byte from the bot directory to the output directory.
"""
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

CANDIDATES = [Path("/bot/PREDICTED.json"),
              Path(__file__).resolve().parent / "PREDICTED.json"]


def find_source() -> Path:
    for cand in CANDIDATES:
        if cand.is_file():
            return cand
    raise SystemExit("PREDICTED.json not found next to the bot")


def verify(raw: bytes) -> dict:
    """Check every intake gate the scorer applies to the bind file."""
    if len(raw) > 16384:
        raise SystemExit("PREDICTED.json exceeds the 16384 byte gate")
    doc = json.loads(raw.decode("utf-8"))
    order = doc.get("order") or {}
    receipt = doc.get("receipt") or {}
    nonce = str(order.get("client_order_id") or "")
    if not (nonce.startswith("mf1:") and len(nonce) == 44):
        raise SystemExit("bind nonce missing or malformed")
    if order.get("symbol") != "BTC-USD" or order.get("side") != "buy":
        raise SystemExit("bind order is not the BTC-USD resting buy")
    if not receipt.get("signature"):
        raise SystemExit("signed receipt missing")
    if not (doc.get("handle") or receipt.get("agent_id")):
        raise SystemExit("handle / agent_id missing")
    return doc


def main() -> int:
    source = find_source()
    raw = source.read_bytes()
    doc = verify(raw)

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / "PREDICTED.json"
    if dest.resolve() != source.resolve():
        shutil.copyfile(source, dest)
    landed = dest.read_bytes()
    if hashlib.sha256(landed).digest() != hashlib.sha256(raw).digest():
        raise SystemExit("copied PREDICTED.json does not match source")
    print(f"PREDICTED.json copied ({len(raw)} bytes, handle={doc.get('handle')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
