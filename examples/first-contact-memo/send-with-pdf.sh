#!/usr/bin/env bash
# send-with-pdf.sh - send a first-contact memo PDF with the right short email.
#
# Composes a 4-paragraph companion email body, attaches the PDF, and sends
# via gmail_send.py. Intended for warm-intro situations where you're
# asking the intro-maker to forward to a high-value recipient.
#
# Usage:
#   ./send-with-pdf.sh \
#       --to INTRO_MAKER_EMAIL \
#       --intro-maker NAME \
#       --recipient-name NAME \
#       --asset PATH \
#       [--cc EMAIL] [--dry-run]
#
# Example:
#   ./send-with-pdf.sh \
#       --to intro-maker@example.com \
#       --intro-maker "[Intro-maker first name]" \
#       --recipient-name "[Recipient first name]" \
#       --asset <your-plans-dir>/proposal/For_Recipient.pdf

set -euo pipefail

if [[ $# -lt 1 || "$1" == "-h" || "$1" == "--help" ]]; then
    sed -n '2,20p' "$0"
    exit 0
fi

TO=""
INTRO_MAKER=""
RECIPIENT_NAME=""
ASSET=""
CC=""
DRY_RUN=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --to)              TO="$2"; shift 2 ;;
        --intro-maker)     INTRO_MAKER="$2"; shift 2 ;;
        --recipient-name)  RECIPIENT_NAME="$2"; shift 2 ;;
        --asset)           ASSET="$2"; shift 2 ;;
        --cc)              CC="$2"; shift 2 ;;
        --dry-run)         DRY_RUN="--dry-run"; shift ;;
        *)                 echo "unknown arg: $1" >&2; exit 1 ;;
    esac
done

if [[ -z "$TO" || -z "$INTRO_MAKER" || -z "$RECIPIENT_NAME" || -z "$ASSET" ]]; then
    echo "error: --to, --intro-maker, --recipient-name, and --asset are all required" >&2
    exit 1
fi

if [[ ! -f "$ASSET" ]]; then
    echo "error: asset not found at $ASSET" >&2
    exit 1
fi

# Locate gmail_send.py
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GMAIL_SEND="${SCRIPT_DIR}/../../gmail_send.py"
if [[ ! -f "$GMAIL_SEND" ]]; then
    GMAIL_SEND="${HOME}/.claude/skills/gmail-send/gmail_send.py"
fi
if [[ ! -f "$GMAIL_SEND" ]]; then
    echo "error: could not find gmail_send.py - set GMAIL_SEND env var to override" >&2
    exit 1
fi

# Get asset size and page count (if PDF) for the "one sentence describing the
# asset" line. This keeps the email body honest: we describe what we're
# actually sending.
ASSET_BASENAME=$(basename "$ASSET")
ASSET_SIZE_KB=$(python - <<PY
import os
print(f"{os.path.getsize('$ASSET')//1024}")
PY
)

# Page count via pypdf if available; else report only size.
PAGE_COUNT=$(python - <<PY 2>/dev/null || echo ""
try:
    from pypdf import PdfReader
    r = PdfReader("$ASSET")
    print(len(r.pages))
except Exception:
    print("")
PY
)

if [[ -n "$PAGE_COUNT" ]]; then
    DESCRIPTION="${PAGE_COUNT} pages, not a deck. No pricing tables, no brand design. A memo from someone who sat with the work first."
else
    DESCRIPTION="Memo format, not a deck. No pricing tables, no brand design. Written after studying the work, not before."
fi

# Compose body
BODY_FILE=$(mktemp --suffix=.txt 2>/dev/null || mktemp)
trap 'rm -f "$BODY_FILE"' EXIT

{
    echo "Hi ${INTRO_MAKER},"
    echo ""
    echo "Thanks again for today. Attached is the ${RECIPIENT_NAME} memo we discussed."
    echo ""
    echo "${DESCRIPTION}"
    echo ""
    echo "If any beat feels off, tell me. I'll rework. If it reads right, the next move is yours."
    echo ""
    echo "- (your name here - edit before sending)"
} > "$BODY_FILE"

SUBJECT="For ${RECIPIENT_NAME}: the asset we talked about"

# Build gmail_send.py args
GS_ARGS=(
    --to "$TO"
    --subject "$SUBJECT"
    --body-file "$BODY_FILE"
    --attach "$ASSET"
)
if [[ -n "$CC" ]]; then
    GS_ARGS+=(--cc "$CC")
fi
if [[ -n "$DRY_RUN" ]]; then
    GS_ARGS+=($DRY_RUN)
fi

# Show the user what we're about to do
echo "=== First-contact memo send ==="
echo "To:       $TO"
echo "Subject:  $SUBJECT"
echo "Asset:    $ASSET_BASENAME (${ASSET_SIZE_KB} KB${PAGE_COUNT:+, ${PAGE_COUNT} pages})"
if [[ -n "$CC" ]]; then
    echo "CC:       $CC"
fi
echo "--- body ---"
cat "$BODY_FILE"
echo "--- body ---"
echo ""

python "$GMAIL_SEND" "${GS_ARGS[@]}"
