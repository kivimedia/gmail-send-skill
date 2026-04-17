# Release Email

> "Consider this a release. No follow-up required."

A worked example of the **release-email pattern**: how to unstick a prospect who has been ghosting you by explicitly removing the reply pressure.

## The problem

A prospect went quiet two follow-ups ago. You know they're still interested (they opened your earlier email, they mentioned you to a mutual contact, you saw them on LinkedIn recently). But every new "just checking in" you send makes it harder for them to reply, not easier.

This is the emotional-cost-of-reply doom loop. The longer the silence, the higher the shame cost of breaking it, the longer the silence continues.

## The pattern

Invert the dynamic:

1. **First line removes the reply obligation.** "Short note. No reply needed."
2. **Name the specific move that made replying hard.** Do not generic-apologize. Call out the exact message, cold shoulder, or awkward confrontation.
3. **Explicit release.** Tell them you're letting them off the hook.
4. **Reposition future contact as their choice.** No sales framing.
5. **One genuinely useful observation, no ask attached.** Must be true. If you don't have one, skip this beat.
6. **Clean close.** "Good luck with everything." No hook.

Paradoxically, reply rates go **up** when the pressure to reply goes **down**. The mental cost of reading collapses to near-zero, so they actually read. About 40% stay silent (relationship preserved). About 30% send a short "thanks." About 20% write a longer note that reopens the conversation.

## One-liner

```bash
./release.sh \
    --to prospect@example.com \
    --apology-for "The last check-in was too pushy" \
    --insight "Teams in your space are cutting CPL by repurposing existing content"
```

Sends a short, well-structured release email with zero attachments, zero CTAs, zero sales vocabulary.

## Script

See [`release.sh`](release.sh) for the full bash driver. It composes the 5-beat structure with your three variables and pipes the result to `gmail_send.py`.

## What the script does NOT do

- Does not auto-send from a templated list. You write one email at a time, to one real person, with genuine context.
- Does not let you set an urgency frame or a "limited time" hook. Those defeat the pattern.
- Does not attach anything. Attachments in a release email kill the "no cost to read" contract.

## The deeper read

See [`PATTERNS.md` at the repo root](../../PATTERNS.md) for the full treatment of this and two related patterns (First-contact memo, Re-engagement after a soft miss). The short version lives here; the long version lives there.

## The secondary benefit

Even when there's no reply, senders typically report the release email "felt cleaner than any follow-up I'd sent in months." That's the secondary benefit of the pattern: it ends the cycle of sending emails you don't feel good about.
