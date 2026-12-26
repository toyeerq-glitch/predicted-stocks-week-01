"""Offline make.fun sandbox entry point."""
import argparse
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

NAME = "PREDICTED.json"
LIMIT = 16384


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON field")
    return obj


def reject_constant(token):
    raise ValueError(f"invalid JSON constant {token}")


def validate(raw):
    if len(raw) > LIMIT:
        raise ValueError("receipt exceeds 16,384 bytes")
    doc = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields,
                     parse_constant=reject_constant)
    if not isinstance(doc, dict):
        raise ValueError("expected a JSON object")
    order, receipt = doc.get("order"), doc.get("receipt")
    if not isinstance(order, dict) or not isinstance(receipt, dict):
        raise ValueError("expected order and receipt objects")
    def present(value):
        return isinstance(value, str) and bool(value.strip())
    if not (present(doc.get("handle")) or present(receipt.get("agent_id"))):
        raise ValueError("missing handle or receipt.agent_id")
    if not present(receipt.get("signature")):
        raise ValueError("missing receipt.signature")
    nonce = order.get("client_order_id")
    if not isinstance(nonce, str) or not re.fullmatch("mf1:[a-z2-7]{40}", nonce):
        raise ValueError("invalid bind nonce")


def write_atomic(destination, raw):
    # Stage on the same filesystem so readers never see a partial copy.
    with NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
        staged = Path(stream.name)
        try:
            stream.write(raw)
            stream.close()
            staged.replace(destination)
        finally:
            stream.close()
            staged.unlink(missing_ok=True)


def package(root, output):
    source = root / NAME
    if source.is_symlink():
        raise ValueError("expected a regular receipt file, not a symbolic link")
    if not source.is_file():
        raise ValueError(f"Missing {source}. Obtain the genuine predicted.gg binding receipt first.")
    if root.resolve() == output.resolve():
        raise ValueError("choose an output directory separate from the receipt source")
    with source.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    validate(raw)
    output.mkdir(parents=True, exist_ok=True)
    write_atomic(output / NAME, raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("/output"))
    args = parser.parse_args()
    try:
        package(Path(__file__).resolve().parent, args.output)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"{NAME}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
