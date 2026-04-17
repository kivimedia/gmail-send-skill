#!/usr/bin/env python3
"""
gmail-send: Send Gmail messages with optional attachments via the
gws-authenticated Gmail API.

Why this exists:
  gws gmail +send does NOT support attachments (see `gws gmail +send --help`).
  Using the raw API with a base64-encoded message in --json fails on Windows
  when the message exceeds ~32 KB due to the ARG_MAX command-line limit.

  This tool solves both: it builds the MIME message, writes it to a temp file,
  and uses gws gmail users messages send --upload to stream it via multipart
  upload. Works for any size up to Gmail's 25 MB per-message limit.

Usage:
  gmail-send --to EMAIL --subject STR (--body STR | --body-file PATH) \\
             [--attach PATH ...] [--cc EMAIL] [--bcc EMAIL] \\
             [--html] [--from-name NAME] [--thread-id ID] \\
             [--dry-run] [--json]

Examples:
  # Plain text to one recipient
  gmail-send --to alice@example.com --subject "Hi" --body "Hello Alice"

  # With a PDF attachment
  gmail-send --to client@co.com --subject "Proposal attached" \\
             --body-file body.txt --attach proposal.pdf

  # HTML body, multiple attachments, reply in existing thread
  gmail-send --to team@co.com --subject "Re: Weekly" --body-file digest.html \\
             --html --attach report.pdf --attach appendix.xlsx \\
             --thread-id THREAD_ID_HEX

  # Dry run (print request details, don't send)
  gmail-send --to alice@example.com --subject "Test" --body "Hi" --dry-run

Exit codes:
  0 = sent
  1 = argument error
  2 = send failed (Gmail API error)
  3 = missing attachment
"""

import argparse
import json
import platform
import subprocess
import sys
import tempfile
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email.mime.application import MIMEApplication
from email import encoders
from pathlib import Path

# Force UTF-8 output on Windows
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


# --------------------------------------------------------------------------
# Locate gws (handles Windows .cmd wrapper that subprocess doesn't auto-find)
# --------------------------------------------------------------------------

def find_gws():
    """Return the full path to the gws executable."""
    if platform.system().lower() == "windows":
        candidates = [
            Path.home() / "AppData" / "Roaming" / "npm" / "gws.cmd",
            Path("C:/Program Files/nodejs/gws.cmd"),
        ]
        for c in candidates:
            if c.exists():
                return str(c)
    # Fallback: rely on PATH
    return "gws"


# --------------------------------------------------------------------------
# MIME building
# --------------------------------------------------------------------------

def _guess_mime_subtype(path: Path):
    """Pick a sensible MIMEBase subtype for common file types."""
    ext = path.suffix.lower().lstrip(".")
    # MIMEApplication handles most binary files and sets application/<subtype>
    return ext or "octet-stream"


def build_mime(
    to: str,
    subject: str,
    body: str,
    *,
    from_addr: str = None,
    from_name: str = None,
    cc: str = None,
    bcc: str = None,
    html: bool = False,
    attachments=None,
) -> bytes:
    """Build an RFC 2822 message as bytes. Multipart if attachments exist."""
    attachments = attachments or []

    # Build the "From" header. If from_addr not given, leave it to Gmail API
    # to use the authenticated account.
    from_header = None
    if from_addr and from_name:
        from_header = f"{from_name} <{from_addr}>"
    elif from_addr:
        from_header = from_addr

    if attachments:
        msg = MIMEMultipart()
        # Attach the body first
        body_subtype = "html" if html else "plain"
        msg.attach(MIMEText(body, body_subtype, "utf-8"))
        # Attach files
        for att_path in attachments:
            p = Path(att_path)
            if not p.exists():
                raise FileNotFoundError(f"Attachment not found: {att_path}")
            with open(p, "rb") as f:
                data = f.read()
            subtype = _guess_mime_subtype(p)
            if p.suffix.lower() == ".pdf":
                part = MIMEBase("application", "pdf")
                part.set_payload(data)
                encoders.encode_base64(part)
            else:
                part = MIMEApplication(data, _subtype=subtype)
            part.add_header(
                "Content-Disposition",
                f'attachment; filename="{p.name}"',
            )
            msg.attach(part)
    else:
        body_subtype = "html" if html else "plain"
        msg = MIMEText(body, body_subtype, "utf-8")

    msg["To"] = to
    msg["Subject"] = subject
    if from_header:
        msg["From"] = from_header
    if cc:
        msg["Cc"] = cc
    if bcc:
        msg["Bcc"] = bcc

    return msg.as_bytes()


# --------------------------------------------------------------------------
# Gmail API call via gws
# --------------------------------------------------------------------------

def send_via_gws(
    mime_bytes: bytes,
    *,
    dry_run: bool = False,
    gws_cmd: str = None,
) -> dict:
    """Write the MIME bytes to a temp file and call gws to send via
    multipart upload. Returns the API response dict."""
    gws_cmd = gws_cmd or find_gws()

    # Write to temp file so we avoid Windows ARG_MAX issues on large messages.
    with tempfile.NamedTemporaryFile(suffix=".eml", delete=False) as tf:
        tf.write(mime_bytes)
        mime_path = tf.name

    try:
        params = {"userId": "me"}

        cmd = [
            gws_cmd, "gmail", "users", "messages", "send",
            "--params", json.dumps(params),
            "--upload", mime_path,
            "--upload-content-type", "message/rfc822",
            "--format", "json",
        ]
        if dry_run:
            cmd.append("--dry-run")

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(
                f"gws send failed (exit {result.returncode}).\n"
                f"STDOUT: {result.stdout}\n"
                f"STDERR: {result.stderr}"
            )

        out = result.stdout
        if "{" in out:
            out = out[out.index("{"):]
        return json.loads(out) if out.strip() else {}
    finally:
        try:
            Path(mime_path).unlink()
        except Exception:
            pass


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def build_parser():
    p = argparse.ArgumentParser(
        prog="gmail-send",
        description="Send Gmail messages with optional attachments via gws.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    p.add_argument("--to", required=True, help="Recipient email address")
    p.add_argument("--subject", required=True, help="Email subject")

    body_group = p.add_mutually_exclusive_group(required=True)
    body_group.add_argument("--body", help="Email body as inline string")
    body_group.add_argument("--body-file", help="Read email body from file")

    p.add_argument("--attach", action="append", default=[],
                   help="Attach file (repeatable for multiple attachments)")
    p.add_argument("--cc", help="CC recipients (comma-separated)")
    p.add_argument("--bcc", help="BCC recipients (comma-separated)")
    p.add_argument("--html", action="store_true",
                   help="Treat body as HTML (default: plain text)")
    p.add_argument("--from-addr", help="Override From address "
                   "(default: authenticated user)")
    p.add_argument("--from-name", help="Display name for From header")
    p.add_argument("--dry-run", action="store_true",
                   help="Validate but don't actually send")
    p.add_argument("--json", action="store_true",
                   help="Output response as JSON")

    return p


def main():
    args = build_parser().parse_args()

    # Load body from file if requested
    if args.body_file:
        try:
            body = Path(args.body_file).read_text(encoding="utf-8")
        except FileNotFoundError:
            print(f"ERROR: body file not found: {args.body_file}", file=sys.stderr)
            sys.exit(1)
    else:
        body = args.body

    # Verify attachments exist up front
    for att in args.attach:
        if not Path(att).exists():
            print(f"ERROR: attachment missing: {att}", file=sys.stderr)
            sys.exit(3)

    # Build MIME
    try:
        mime_bytes = build_mime(
            to=args.to,
            subject=args.subject,
            body=body,
            from_addr=args.from_addr,
            from_name=args.from_name,
            cc=args.cc,
            bcc=args.bcc,
            html=args.html,
            attachments=args.attach,
        )
    except FileNotFoundError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(3)

    size_kb = len(mime_bytes) / 1024
    if not args.json:
        print(f"MIME size: {size_kb:.1f} KB")
        print(f"To:        {args.to}")
        print(f"Subject:   {args.subject}")
        print(f"Attach:    {len(args.attach)} file(s)")
        if args.dry_run:
            print("Dry-run: would send but stopping here.")

    # Send
    try:
        response = send_via_gws(
            mime_bytes,
            dry_run=args.dry_run,
        )
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)

    if args.json:
        print(json.dumps(response, indent=2))
    else:
        if args.dry_run:
            print("Dry-run complete.")
        else:
            print(f"SENT")
            print(f"  Message ID: {response.get('id', '(unknown)')}")
            print(f"  Thread ID:  {response.get('threadId', '(unknown)')}")
            print(f"  Labels:     {response.get('labelIds', [])}")


if __name__ == "__main__":
    main()
