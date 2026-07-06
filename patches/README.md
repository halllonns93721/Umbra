# Patches

Patches are organized by milestone and applied in numeric order within each
milestone. Each patch is a `git format-patch`-style `.patch` file OR a small
Python/sed script under `apply/` when a real diff would be too fragile.

## Layering (see docs/ARCHITECTURE.md)

```
L0  upstream base       risin42/NagramX @ dev (LIVE)                  (inherited)
                        = Nagram + AyuGram + exteraGram + Cherrygram features
                        (ghost mode, anti-delete/anti-recall, local premium)
L1  STEP 0              signing + API keys via local.properties         (this milestone)
                        (NO source patches — NagramX reads everything from
                         local.properties already)
L2  P1 core             verify/extend AyuGram features already inherited (mostly toggles)
L3  P1 QoL              deep UI, Monet themes, reworked player, etc.    (mostly inherited)
L4  P1 unique           masks, decoy mode, IFTTT automation,            (NEW native patches)
                        deferred self-destruct (caveat), geo profiles,
                        timeline mode, focus inbox, theme-as-code,
                        plugin store
L5  P2 tunnel           in-process AmneziaWG (wireguard-go netstack)    (NEW native)
                        + local SOCKS5, MTProto fallback
L6  P3 AI               Chaquopy port (STEP 0.5) + Python plugin +      (NEW plugin + server)
                        self-hosted Ollama over tunnel; in-chat actions;
                        semantic search via local embeddings
```

## STEP 0 note: zero source patches

NagramX reads ALL of these from `local.properties` (or `LOCAL_PROPERTIES` env):

| Purpose | local.properties keys |
|---------|----------------------|
| Signing | `KEYSTORE_PASS`, `ALIAS_NAME`, `ALIAS_PASS` (+ keystore file at `TMessagesProj/release.keystore`) |
| API keys | `TELEGRAM_APP_ID`, `TELEGRAM_APP_HASH` |
| SDK | `sdk.dir` |

So STEP 0 needs **no source patches** — just keystore install + local.properties.
Patches start at P1.

## Naming

```
patches/<milestone>/<NNNN>-<slug>.patch
patches/<milestone>/apply/<NNNN>-<slug>.sh
```

## Rule

Every patch must:
1. Be independently revertible (`git revert` or `apply/NNNN-revert.sh`).
2. Expose a settings toggle (no hard-coded behavior). "Modular and independently
   toggleable" is a hard project requirement.
3. Carry a header comment naming the upstream file(s) touched and the feature it
   enables.
4. Be marked `[UNVERIFIED]` until you confirm it compiles + the feature works on
   device. I will mark them as I author them; you flip the tag after verifying.
