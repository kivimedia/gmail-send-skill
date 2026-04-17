#!/usr/bin/env bash
# release.sh - send a "release email" to a ghosting prospect.
#
# Composes the 5-beat release pattern from 3 variables, writes the body
# to a temp file, then invokes gmail_send.py.
#
# Usage:
#   ./release.sh --to EMAIL --apology-for "STRING" [--insight "STRING"] [--dry-run]
#
# Examples:
#   ./release.sh \
#       --to prospect@example.com \
#       --apology-for "my March message was pushy" \
#       --insight "teams in your space are cutting lead cost in half by repurposing existing content into multiple pieces"
#
#   # Without the optional insight
#   ./release.sh --to alice@example.com --apology-for "the last follow-up was too salesy"
#
#   # Dry run to inspect the body before sending
#   ./release.sh --to test@example.com --apology-for "foo" --insight "bar" --dry-run

set -euo pipefail

if [[ $# -lt 1 || "$1" == "-h" || "$1" == "--help" ]]; then
    sed -n '2,20p' "$0"
    exit 0
fi

TO=""
APOLOGY_FOR=""
INSIGHT=""
DRY_RUN=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --to)           TO="$2"; shift 2 ;;
        --apology-for)  APOLOGY_FOR="$2"; shift 2 ;;
        --insight)      INSIGHT="$2"; shift 2 ;;
        --dry-run)      DRY_RUN="--dry-run"; shift ;;
        *)              echo "unknown arg: $1" >&2; exit 1 ;;
    esac
done

if [[ -z "$TO" || -z "$APOLOGY_FOR" ]]; then
    echo "error: --to and --apology-for are required" >&2
    exit 1
fi

# Locate gmail_send.py (installed as a skill, or alongside this repo clone)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GMAIL_SEND="${SCRIPT_DIR}/../../gmail_send.py"
if [[ ! -f "$GMAIL_SEND" ]]; then
    GMAIL_SEND="${HOME}/.claude/skills/gmail-send/gmail_send.py"
fi
if [[ ! -f "$GMAIL_SEND" ]]; then
    echo "error: could not find gmail_send.py - set GMAIL_SEND env var to override" >&2
    exit 1
fi

# Recipient's first name for the greeting. Just the local part before @,
# capitalized. Good enough for most cases. Override with --recipient-name
# if you need it explicit (not implemented here for simplicity).
FIRST_NAME=$(python - <<PY
email = "$TO"
local = email.split("@", 1)[0]
# Strip dots and digits often appended: "jane.doe1" -> "Jane"
import re
core = re.split(r"[.\-_]", local)[0]
core = re.sub(r"\d+$", "", core)
print(core.capitalize() if core else "there")
PY
)

# Compose the 5-beat body
BODY_FILE=$(mktemp --suffix=.txt 2>/dev/null || mktemp)
trap 'rm -f "$BODY_FILE"' EXIT

{
    echo "$FIRST_NAME,"
    echo ""
    echo "Short note. No reply needed."
    echo ""
    echo "Re-reading my recent emails, I think I made it harder for you to respond, not easier. $APOLOGY_FOR. That's on me, not you."
    echo ""
    echo "So consider this a release. No follow-up required. If we ever do find a reason to work together, it'll be because the timing actually works, not because I kept pushing."
    if [[ -n "$INSIGHT" ]]; then
        echo ""
        echo "One thing from the last month you might find useful anyway: $INSIGHT."
    fi
    echo ""
    echo "Good luck with everything."
    echo ""
    echo "- (your name here - edit before sending)"
} > "$BODY_FILE"

# If dry-run, show the body and bail before invoking gmail_send.
if [[ "$DRY_RUN" == "--dry-run" ]]; then
    echo "=== Release email preview ==="
    echo "To:      $TO"
    echo "Subject: Letting you off the hook"
    echo "---"
    cat "$BODY_FILE"
    echo "---"
    echo "(dry run - not sent)"
    exit 0
fi

# Send
python "$GMAIL_SEND" \
    --to "$TO" \
    --subject "Letting you off the hook" \
    --body-file "$BODY_FILE"
