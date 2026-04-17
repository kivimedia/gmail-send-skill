# First-Contact Memo

> "Here's the asset we talked about."

A worked example of the **first-contact memo pattern**: sending a warm-intro asset to a high-value contact via a mutual, with the right companion email body.

## The problem

A mutual contact has offered to introduce you to their high-value client. They've asked you to send "something they can forward." Two readers will see this message before the recipient decides anything:

1. The intro-maker, who is staking their reputation on the forward
2. The recipient, who pattern-matches within the first paragraph

Most proposals fail both readers. A Canva deck with stock photography, pricing comparison tables, and "SIGN UP NOW" buttons signals "marketing agency" before a word is read. That pattern match kills high-value intros with sophisticated recipients.

## The pattern

The email body and the attached asset must match in tone. Both should be:

1. **Short.** Three to four paragraphs in the email, three to four pages in the memo.
2. **Personal.** Title the attachment "For [Recipient Name]" not "Proposal: [Service]."
3. **Typography-first, no design.** Plain serif, black text, conservative margins. Design flourishes signal marketing, not thought.
4. **Anchored in the recipient's actual work.** Quote specific episodes, articles, guests, or projects of theirs in the asset. Generic templates are the enemy.
5. **Pricing plain, no CTAs.** Numbers with no buttons, no "book now," no QR codes.
6. **Explicit permission for the intro-maker to push back.** "If the tone feels off, tell me. I'll rework. No ego."

## The companion email body is also the pattern

The email that carries the attachment sets the tone. Keep it as restrained as the asset.

```
Hi [Intro-maker],

Thanks again for today. Attached is the [Recipient] memo we discussed.

[One sentence describing the asset: length + what it's not]

If any beat feels off, tell me. I'll rework. If it reads right, the next move is yours.

- [Your first name]
```

Four short paragraphs. No subject hype, no social proof, no "as discussed." The intro-maker reads in 10 seconds and decides whether to forward.

## One-liner

```bash
./send-with-pdf.sh \
    --to intro-maker@example.com \
    --intro-maker "[Intro-maker first name]" \
    --recipient-name "[Recipient first name]" \
    --asset <your-plans-dir>/proposal/For_Recipient.pdf
```

This composes the 4-paragraph companion email, attaches the PDF, and sends. Zero boilerplate, zero design flourishes, zero marketing voice.

## Script

See [`send-with-pdf.sh`](send-with-pdf.sh) for the full bash driver. Validates the attachment exists, composes the body from variables, invokes `gmail_send.py`.

## What the script does NOT do

- Does not generate the PDF itself. You build the asset separately (python-docx + docx2pdf, LibreOffice, Pages, InDesign, whatever). This script sends it.
- Does not include testimonials in the email body. Testimonials are marketing signals. At this stage they reduce credibility, not build it.
- Does not include a scheduling link. "The next move is yours" is the scheduling link.

## The deeper read

See [`PATTERNS.md` at the repo root](../../PATTERNS.md) for the full treatment of this and two related patterns. The short version lives here; the long version lives there.

## The signal it sends

A 4-paragraph companion email paired with a typography-first memo tells the intro-maker: you treated the recipient as a specific person, not a lead. That's what unlocks the forward. Decks, logos, and pricing tables signal the opposite.
