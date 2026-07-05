# Patches

Patches are organized by milestone and applied in numeric order within each
milestone. Each patch is a `git format-patch`-style `.patch` file OR a small
Python/sed script under `apply/` when a real diff would be too fragile.

## Layering (see docs/ARCHITECTURE.md)

```
L0  upstream base       AyuGram4A = exteraGram + Chaquopy engine   (inherited)
L1  STEP 0              signing + api-key swap                      (this milestone)
L2  P1 core (AyuGram)   ghost mode, deleted/edited history,         (mostly inherited —
                        message filters, self-destruct media,         just wire toggles)
                        local premium
L3  P1 QoL              deep UI, Monet themes, reworked player,      (inherited from
                        no-compress media, translator, square          exteraGram)
                        avatars, contact-sync OFF, etc.
L4  P1 unique           masks, decoy mode, IFTTT automation,         (NEW native patches)
                        deferred self-destruct (caveat), geo profiles,
                        timeline mode, focus inbox, theme-as-code,
                        plugin store
L5  P2 tunnel           in-process AmneziaWG (wireguard-go netstack) (NEW native)
                        + local SOCKS5, MTProto fallback
L6  P3 AI               Python plugin (Chaquopy) + self-hosted       (NEW plugin + server)
                        Ollama over tunnel; in-chat actions;
                        semantic search via local embeddings
```

## Naming

```
patches/<milestone>/<NNNN>-<slug>.patch
patches/<milestone>/apply/<NNNN>-<slug>.sh
```

Examples:
- `patches/step0/0001-signing-apply-from.patch` (currently applied via script instead)
- `patches/p1/0010-ghost-mode-toggle.patch`
- `patches/p2/0001-wireguard-go-netstack-so.patch`
- `patches/p3/0010-ai-summarize-action.py`

## Rule

Every patch must:
1. Be independently revertible (`git revert` or `apply/NNNN-revert.sh`).
2. Expose a settings toggle (no hard-coded behavior). "Modular and independently
   toggleable" is a hard project requirement.
3. Carry a header comment naming the upstream file(s) touched and the feature it
   enables.
4. Be marked `[UNVERIFIED]` until you confirm it compiles + the feature works on
   device. I will mark them as I author them; you flip the tag after verifying.
