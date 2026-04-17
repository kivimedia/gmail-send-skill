# gmail-send

> Your AI assistant can read your Gmail. It can triage, reply, search, and send plain text. But attach a PDF to a send? Hit a wall. `gws gmail +send` says "use the raw API." The raw API fails silently on Windows above 20 KB. This fixes both.

A read-write CLI that lets any agent (Claude Code, Cursor, Copilot, or a shell script) send Gmail with file attachments, reliably, across platforms.

## What you get that `gws` alone doesn't

| Need | `gws gmail +send` | `gmail-send` |
|---|---|---|
| Send a PDF, DOCX, XLSX, or image | Not supported. `--help` points you at "the raw API." | One flag: `--attach file.pdf`. Repeatable. |
| Send anything larger than ~20 KB on Windows | Silent fail with `WinError 206`. | Streams via multipart upload. Works up to Gmail's 25 MB cap. |
| Multiple attachments, HTML body, CC/BCC in one call | You'd hand-build the MIME and hit the same ARG_MAX wall. | Native flags. `--attach` repeats, `--html` toggles, `--cc` / `--bcc` comma-separate. |
| Preview before sending (high-stakes messages) | None. | `--dry-run` builds the full MIME and shows it without calling the API. |
| Auth setup | Reuses your `gws` login. | Same. Reuses your `gws` login. No new credentials. |

Three gaps, one tool, ~290 lines of auditable Python. No new auth, no new dependencies, no telemetry.

### "Can you just send that for me? With the attachment?"

- "Send this proposal PDF to the client we talked about."
- "Reply to the invoice thread with the updated spreadsheet."
- "Fire the release email to the ghosting prospect and BCC me."
- "Email the quarterly report to the team. Attach the deck and the raw CSV."
- "Send these three invoices to accounting with a short note."

Without this skill, the answer is "I can draft it but you'll need to paste it into Gmail yourself." With it, the answer is one command and a message ID.

## Why this matters

Everything else about Gmail automation is already solved. [`gws`](https://github.com/googleworkspace/cli) ships a perfectly good auth story, read/search/label/reply commands, and triage workflows. What it doesn't ship, by its own admission, is attachment support. Its `--help` points you at "the raw API" and leaves you there.

The raw API works. Except on Windows. Attachments push your base64-encoded RFC 2822 message past the ~32 KB command-line argument limit, and `subprocess.run` dies with `WinError 206: The filename or extension is too long`. The worst kind of failure: the message never sends, and the error looks like a path bug rather than a size bug.

This skill is that bridge. It builds the MIME correctly, writes it to a temp file, and uses gws's `--upload` flag (multipart upload) instead of inline `--json`. Messages stream through instead of getting encoded into a command line. No size ceiling except Gmail's own 25 MB per-message cap.

## Install in 30 seconds

Requires Python 3.8 or newer and [gws](https://github.com/googleworkspace/cli) on your PATH (`npm install -g @googleworkspace/cli`). No pip install, no additional dependencies.

```bash
# Option A: as a Claude Code skill (auto-discovered)
git clone https://github.com/kivimedia/gmail-send-skill.git ~/.claude/skills/gmail-send

# Option B: anywhere you want
git clone https://github.com/kivimedia/gmail-send-skill.git
cd gmail-send-skill
python gmail_send.py --help
```

Optional shell alias:

```bash
# bash / zsh
alias gsend='python ~/.claude/skills/gmail-send/gmail_send.py'
```

```powershell
# PowerShell ($PROFILE)
function gsend { python "$env:USERPROFILE\.claude\skills\gmail-send\gmail_send.py" @args }
```

That's it. Works on Windows, macOS, and Linux. Uses whichever Gmail account gws is already authenticated to.

## Quick start

```bash
# Plain text, no attachment
python gmail_send.py --to alice@example.com --subject "Hi" --body "Hello Alice"

# With a PDF attachment. Body from a file avoids shell-quoting pain.
python gmail_send.py \
    --to client@example.com \
    --subject "Proposal attached" \
    --body-file body.txt \
    --attach proposal.pdf

# HTML body, multiple attachments, CC'd
python gmail_send.py \
    --to team@co.com --cc manager@co.com \
    --subject "Weekly digest" \
    --body-file digest.html --html \
    --attach report.pdf --attach raw-data.xlsx

# Dry run first for anything high-stakes
python gmail_send.py --to test@example.com --subject "Test" --body "Hi" --dry-run
```

## Commands and flags

This is a single-command tool. There's only one invocation pattern.

| Flag | Required | Description |
|---|---|---|
| `--to EMAIL` | yes | Recipient |
| `--subject STR` | yes | Subject line |
| `--body STR` | one of | Body as inline string |
| `--body-file PATH` | one of | Body from a UTF-8 file (preferred for multi-paragraph) |
| `--attach PATH` | no | Attach a file. Repeatable for multiple attachments. |
| `--cc EMAIL` | no | CC recipients, comma-separated |
| `--bcc EMAIL` | no | BCC recipients, comma-separated |
| `--html` | no | Treat the body as HTML |
| `--from-addr ADDR` | no | Override From address |
| `--from-name NAME` | no | Display name for From header |
| `--dry-run` | no | Build and validate but don't send |
| `--json` | no | Output the API response as JSON (for scripting) |

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Sent successfully |
| 1 | Argument or body-file error |
| 2 | Send failed (Gmail API error) |
| 3 | Attachment file missing |

## Safety and privacy (the serious bit)

An email-sending tool used by AI agents has a specific threat model. This skill is built to be boring in all the ways that matter.

**Your auth stays where it already lives.**

- No new credentials are collected or stored.
- OAuth flows entirely through gws's existing keyring storage. This skill never sees, handles, or persists your refresh token.
- If you revoke access in your Google account settings, this skill stops working immediately. There is no second auth path.

**Sends are explicit, not retried, not queued.**

- Every invocation is a single, intentional API call. No silent retries on transient failures (you see the error).
- No outbox, no cron, no background jobs. Exit the command and nothing is still running.
- `--dry-run` validates the full MIME message locally and returns without calling the API. Use it before anything high-stakes.

**Injection-safe by construction.**

- MIME headers are set via Python's stdlib `email` package using typed setters. User-supplied strings never get interpolated into header templates.
- The Body is attached as `MIMEText` with an explicit UTF-8 charset. HTML mode requires the explicit `--html` flag.
- Attachments are handled as raw bytes via `MIMEApplication` / `MIMEBase`. The filename is set via `Content-Disposition` header, which the stdlib already escapes.
- Attachment paths are verified to exist before any MIME building begins. Missing file equals exit 3, nothing half-built.
- No shell invocation, no dynamic code evaluation, no subprocess spawning of user-supplied commands. The only subprocess call is to `gws` with a fixed argument list.

If an agent tries to send a body containing `'; DROP TABLE users; --` or `<script>alert(1)</script>`, those become plain text or HTML inside the message body exactly as the agent would want. They do not affect this tool's behavior.

**Nothing is logged externally.**

- No telemetry, no analytics, no phone-home.
- The only outbound network call is from gws to `gmail.googleapis.com`. This skill does not make its own network calls.
- The temp file holding the MIME bytes lives in the OS temp directory for the duration of the upload, then is deleted.

**Open source. Read the code in one sitting.**

The entire tool is a single ~290-line Python file (`gmail_send.py`). No hidden dependencies. You can audit it in 10 minutes.

## How it works

Gmail's API accepts a raw RFC 2822 message, base64url-encoded. The "obvious" way to send one is via `gws gmail users messages send --json '{"raw": "..."}'`. That's what gws's own `--help` footnote tells you to do.

On Windows, once you attach a real file, the base64-encoded message plus all the JSON wrapping plus the rest of the command arguments exceed `CreateProcess`'s argument limit. `subprocess.run` fails with `[WinError 206] The filename or extension is too long`. On Linux/macOS the limit is higher but still finite.

This tool bypasses the inline path entirely:

1. Parses args. If `--body-file`, reads the file as UTF-8.
2. Verifies every attachment exists. Missing attachment returns exit 3 before anything is sent or half-built.
3. Builds a MIME message:
   - No attachments: `MIMEText` (plain or HTML)
   - With attachments: `MIMEMultipart` with each file attached as `MIMEApplication`, or `MIMEBase('application', 'pdf')` for PDFs (which ensures the correct Content-Type)
4. Writes the raw RFC 2822 bytes to a `tempfile.NamedTemporaryFile(suffix='.eml')`.
5. Invokes `gws gmail users messages send --upload <tempfile> --upload-content-type message/rfc822`. This streams the message body via Gmail's multipart upload endpoint rather than inlining it as an argument.
6. Parses the API response (stripping gws's `"Using keyring backend: keyring"` stdout prefix), prints the message ID, thread ID, and labels.
7. Deletes the temp file.

## Beyond just sending: the content patterns

Sending an email reliably is only half the battle. Drafting the right kind of email is the other half.

[`PATTERNS.md`](PATTERNS.md) in this repo documents three high-leverage email content patterns that have worked in practice:

1. **Release email** - unsticking a prospect who has been ghosting you by explicitly removing the reply pressure. Works because most ghosting is emotional-cost-of-reply, not apathy.
2. **First-contact memo** - warm-intro asset to a high-value contact via a mutual. Counters the "this is a marketing agency" pattern match by leading with typography-first, no-design restraint.
3. **Re-engagement after a soft miss** - following up with someone after you missed a promised contact time, with one new signal and a smaller ask.

Each pattern is paired with a runnable example under [`examples/`](examples/).

## Examples

- [`examples/release-email/`](examples/release-email/) - compose a Pattern 1 release email from variables and send it with one command.
- [`examples/first-contact-memo/`](examples/first-contact-memo/) - send a Pattern 2 warm-intro memo with an attached PDF and an appropriate short body.

## Using with Claude Code, Cursor, or any agent

Drop the folder into `~/.claude/skills/gmail-send/` and the Claude skill system surfaces it automatically. For other assistants, point them at `gmail_send.py --help` and they can use it as a tool.

Recipes an agent should know:

1. **User asks to send an email with an attachment:** this tool, not `gws gmail +send`.
2. **User asks to send a plain-text email without attachment:** `gws gmail +send` is simpler. Prefer it.
3. **User asks to reply in-thread:** `gws gmail +reply` handles threading automatically. This tool does not yet (see Limitations).
4. **High-stakes send:** run with `--dry-run` first, show the user the MIME output for confirmation, then send.

## Limitations

- **No in-thread replies yet.** Gmail's threading requires sending the raw message plus `threadId` as inline JSON, which brings back the ARG_MAX problem this tool specifically avoids. For threaded replies, use `gws gmail +reply` if the message is small, or open an issue if you need threaded replies with attachments.
- **Maximum 25 MB per message.** Gmail's limit, not a limitation of this tool.
- **One Gmail account at a time.** Whichever account gws is currently authenticated to.

## Contributing

Issues and PRs welcome. High-value additions:

- In-thread reply support (the raw API accepts a `threadId` field, but it needs a different upload path)
- Outlook/Office 365 backend (different auth, same CLI surface)
- A `--template` flag that applies the PATTERNS.md structures automatically
- Multipart/alternative (HTML + plaintext fallback in one message)

## If this saved you time

If this skill saved you even one "wait, why did that email not send?" moment, a star on GitHub goes a long way. It tells us to keep building this kind of thing, and it helps other people who need the same fix find it.

[Star on GitHub](https://github.com/kivimedia/gmail-send-skill)

Thank you.

## License

MIT. See `LICENSE`.
