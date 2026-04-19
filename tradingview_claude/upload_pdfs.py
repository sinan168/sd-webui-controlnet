"""
One-time script: upload all PDFs from a folder to Anthropic Files API.

Usage:
    python upload_pdfs.py --folder ./my_charts

Saves file IDs to file_ids.json — the server loads this automatically.
"""

import argparse
import json
import os
import sys
from pathlib import Path

import anthropic

FILE_IDS_PATH = Path(__file__).parent / "file_ids.json"


def upload_pdfs(folder: Path, api_key: str) -> None:
    client = anthropic.Anthropic(api_key=api_key)
    pdfs = sorted(folder.glob("*.pdf"))

    if not pdfs:
        print(f"No PDFs found in {folder}")
        sys.exit(1)

    # Load any already-uploaded IDs so re-runs don't duplicate
    existing: dict[str, str] = {}
    if FILE_IDS_PATH.exists():
        existing = json.loads(FILE_IDS_PATH.read_text())

    uploaded: dict[str, str] = dict(existing)

    for pdf in pdfs:
        name = pdf.name
        if name in uploaded:
            print(f"  skip  {name}  (already uploaded: {uploaded[name]})")
            continue

        print(f"  uploading  {name} ...", end=" ", flush=True)
        with open(pdf, "rb") as f:
            response = client.beta.files.upload(
                file=(name, f, "application/pdf"),
            )
        uploaded[name] = response.id
        print(f"done → {response.id}")

    FILE_IDS_PATH.write_text(json.dumps(uploaded, indent=2))
    print(f"\nSaved {len(uploaded)} file ID(s) to {FILE_IDS_PATH}")
    print("Restart the server — it will include all PDFs on every alert.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Upload chart PDFs to Anthropic Files API")
    parser.add_argument("--folder", required=True, help="Folder containing your PDF chart files")
    args = parser.parse_args()

    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    if not api_key:
        # Try loading from .env
        env_file = Path(__file__).parent / ".env"
        if env_file.exists():
            for line in env_file.read_text().splitlines():
                if line.startswith("ANTHROPIC_API_KEY="):
                    api_key = line.split("=", 1)[1].strip()

    if not api_key:
        print("Error: ANTHROPIC_API_KEY not set. Add it to .env or export it.")
        sys.exit(1)

    folder = Path(args.folder).expanduser().resolve()
    if not folder.is_dir():
        print(f"Error: {folder} is not a directory")
        sys.exit(1)

    upload_pdfs(folder, api_key)
