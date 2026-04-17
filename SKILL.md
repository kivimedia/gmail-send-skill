---
name: gmail-send
version: 1.0.0
description: "Send Gmail messages with optional file attachments via the gws-authenticated Gmail API. Fills the gap in `gws gmail +send` which does not support attachments. Handles Windows ARG_MAX limits by streaming messages through multipart upload."
metadata:
  category: "productivity"
  requires:
    bins: ["gws", "python3"]
  cliHelp: "python gmail_send.py --help"
---

# gmail-send

A reusable CLI that fills two real gaps left by `gws gmail +send`:

1. **No attachment support.** The built-in `+send` has no `--attach` flag. `gws gmail +send --help` explicitly directs you to "the raw API" for attachments. This tool wraps that raw API cleanly.
2. **Windows ARG_MAX ceiling.** Base64-encoded MIME messages over ~32 KB (trivially exceeded by any PDF attachment) fail to pass through Windows' command-line argument size limit when sent via inline `--json`. This tool bypasses that by writing the MIME to a temp file and uploading it via gws's `--upload` flag (multipart upload), which streams the body.

## When to use this skill

Use `gmail-send` when you need to send an email that:

- Has one or more file attachments (PDF, DOCX, XLSX, images, any binary)
- Has a long body that would hit command-line length limits
- Is being sent as part of an automated workflow where `gws gmail +send` would be the natural tool if only it supported attachments

Do NOT use this skill for:

- Short plain-text messages with no attachments. `gws gmail +send` is simpler and works fine.
- Sending from a non-Gmail account. This relies on `gws` auth.
- Programmatic email campaigns. Use a proper provider (Resend, SendGrid) for volume.

## Usage

```bash
python "<your-claude-skills-dir>/gmail-send/gmail_send.py" \
    --to recipient@example.com \
    --subject "Proposal attached" \
    --body-file body.txt \
    --attach /path/to/proposal.pdf
```

### Required flags

| Flag | Description |
|---|---|
| `--to EMAIL` | Recipient email address |
| `--subject STR` | Subject line |
| `--body STR` OR `--body-file PATH` | Body as inline string OR read from file (mutually exclusive). Use `--body-file` for multi-paragraph bodies to avoid shell quoting issues. |

### Optional flags

| Flag | Description |
|---|---|
| `--attach PATH` | Attach a file. Repeat for multiple attachments. |
| `--cc EMAIL` | CC recipients, comma-separated |
| `--bcc EMAIL` | BCC recipients, comma-separated |
| `--html` | Treat `--body` / `--body-file` as HTML |
| `--from-addr ADDR` | Override From address (default: authenticated user) |
| `--from-name NAME` | Display name for From header |
| `--dry-run` | Build and validate but don't actually send |
| `--json` | Emit the API response as JSON (useful for scripting) |

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Sent successfully |
| 1 | Argument or body-file error |
| 2 | Send failed (Gmail API error) |
| 3 | Attachment file missing |

## Examples

### Plain text, no attachment

```bash
python gmail_send.py \
    --to alice@example.com \
    --subject "Hello" \
    --body "Hi Alice, just checking in."
```

### With a PDF attachment, multi-paragraph body

```bash
# Write the body to a file first
cat > body.txt <<'EOF'
Hi [Name],

Attached is the proposal we discussed. Let me know what you think.

- [Your first name]
EOF

python gmail_send.py \
    --to recipient@example.com \
    --subject "Proposal: March 2026" \
    --body-file body.txt \
    --attach proposal.pdf
```

### HTML body with multiple attachments, CC'd

```bash
python gmail_send.py \
    --to team@company.com \
    --cc manager@company.com \
    --subject "Weekly digest" \
    --body-file digest.html --html \
    --attach report.pdf \
    --attach raw-data.xlsx
```

### Dry run to validate

```bash
python gmail_send.py \
    --to test@example.com \
    --subject "Dry run test" \
    --body "This should not send" \
    --attach file.pdf \
    --dry-run
```

### Scripted use (JSON output)

```bash
RESPONSE=$(python gmail_send.py \
    --to client@example.com \
    --subject "Invoice" \
    --body-file invoice-email.txt \
    --attach invoice-2026-04.pdf \
    --json)
echo "$RESPONSE" | jq -r '.id'  # extract message ID
```

## How it works

1. Parses args. If `--body-file`, reads the file as UTF-8.
2. Verifies all attachments exist (fails fast with exit code 3 if any are missing).
3. Builds a MIME message:
   - No attachments → `MIMEText` (plain or HTML)
   - With attachments → `MIMEMultipart` with each file attached as `MIMEApplication` or `MIMEBase('application', 'pdf')` for PDFs
4. Writes the raw RFC 2822 bytes to a `tempfile.NamedTemporaryFile(suffix='.eml')`.
5. Invokes `gws gmail users messages send --upload <tempfile> --upload-content-type message/rfc822`. This streams the message body via Gmail's multipart upload endpoint rather than embedding it as a base64 arg, which is what allows arbitrarily large attachments to work on Windows.
6. Parses the returned JSON, prints the message ID / thread ID / labels.
7. Deletes the temp file.

## Why not just use the gws raw API directly?

You can, and that's exactly what this wraps. But the raw call requires:
- Hand-building MIME with correct Content-Type/Disposition headers
- Handling encoding for binary attachments
- Knowing to use `--upload` instead of `--json` to avoid Windows ARG_MAX
- Stripping `gws`'s keyring-backend stdout prefix before JSON-parsing the response

This tool encapsulates all of that so common email-with-attachment use cases become one command.

## Related

- `gws gmail +send`: for simple messages without attachments (lighter, faster)
- `gws gmail +reply`: for replying to a specific message (handles threading)
- `gws gmail users messages send`: the raw API this wraps
