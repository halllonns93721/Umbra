# Confirmed Plan + Corrections

## Milestones

| Milestone | Goal | Status |
|-----------|------|--------|
| **STEP 0** | Clean signed installable AyuGram4A APK, logs in on Android 14, Chaquopy engine on. No new features. | Cookbook delivered `[UNVERIFIED]` |
| **P1** | Unique fork: AyuGram core + exteraGram QoL + unique differentiators, all modularly toggleable. | Not started |
| **P2** | Built-in in-process AmneziaWG tunnel → my own free server; MTProto fallback. No system VPN. | Not started |
| **P3** | Pluggable self-hosted AI (Ollama over tunnel); in-chat actions; semantic search. Cloud fallback OFF by default. | Not started |

## Feature feasibility verdicts

### Feasible (client-side native patches)
- Full flexible Ghost Mode (AyuGram) — inherited if base = AyuGram4A.
- Saved deleted & edited history with custom marks (AyuGram) — inherited.
- Message filters: hide ads/keywords — inherited + extend.
- View self-destructing media after expiry — client refuses to honor delete; inherited.
- Local Premium (cosmetic only) — client-side; inherited.
- Deep UI customization + Monet themes, reworked player, boosted transfer speed,
  send media without compression, translator with selectable provider, search by
  video frame, square avatars, forwarded-message dates, contact sync OFF,
  extra self-destruct timers — inherited from exteraGram/Forkgram lineage.
- **Unique**: per-chat identities ("masks"), decoy mode (fake PIN → clean build),
  local IFTTT automation, geo/context profiles, timeline mode, AI-priority focus
  inbox, theme-as-code, built-in plugin store/manager — NEW native patches.
- Built-in AmneziaWG tunnel (P2).
- AI features (P3).

### Partially feasible — ship with caveat
- **Deferred self-destruct for MY messages in cloud chats**: your client can
  retain the message locally past the timer, but the *recipient's* client and
  the Telegram server (for media) will still delete on expiry. Ship as
  "local retain only" with a clear UI warning. NOT a true server-side bypass.

### Impossible — dropped
- **Surveillance audit / who viewed my online**: Telegram does not expose this.
  Dropped. (Confirmed by you.)

## Decision log (need your ratification)

| ID | Decision | Default |
|----|----------|---------|
| D1 | Base on **AyuGram4A** (inherits Chaquopy) vs. plain exteraGram + manual port | AyuGram4A |
| D2 | STEP 0 uses fork built-in API keys; swap later via script | (your plan) |
| D3 | Smoke-build Arm64, milestone-build Afat | (your plan + my speedup) |
| D4 | You generate keystore locally; `signing.gradle` apply-from'd in | (proposed) |
| D5 | Deferred self-destruct = local-retain-only with caveat | (proposed) |
| D6 | Surveillance/who-viewed = dropped (impossible) | (confirmed) |
| D7 | P2 = in-process wireguard-go (gVisor netstack) + AmneziaWG + local SOCKS5; MTProto fallback | (proposed) |
| D8 | GPLv2 only; no proprietary components | (required) |

## Privacy stance (non-negotiable)
- No telemetry/analytics.
- No private chat content to any third-party cloud.
- AI cloud fallback (Gemini/Groq free tier) is OFF by default and, when enabled
  by the user, only used for explicitly non-sensitive tasks the user selects.
- All AI runs self-hosted on your Oracle instance over the tunnel by default.
