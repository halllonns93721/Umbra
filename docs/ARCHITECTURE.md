# Architecture

## Patch layers

See `patches/README.md` for the L0–L6 layering. Key principle: every feature is
a thin, revertible patch + a settings toggle. Nothing is hard-coded.

## P2 — Built-in tunnel (no system-wide VPN app, DPI-resistant)

> **SUPERSEDED DESIGN NOTE (23 Jul 2026).** The original P2 design (wireguard-go
> in gVisor netstack + a local SOCKS5 front-end + Telegram's native SOCKS5
> setting) is NO LONGER the implementation path — building wireguard-go for
> Android was the wrong cost/risk trade-off. The ACTIVE design uses the prebuilt
> **AmneziaWG Android AAR** (`com.zaneschepke:amneziawg-android:2.3.7`, pkg
> `org.amnezia.awg.*`, Apache-2.0, sha256-pinned) which provides a
> `VpnService`-based backend (`org.amnezia.awg.backend.*`) + native libs
> (`libam-go.so` etc.). See AGENTS.md §7 (Auto-Bypass) and the Notion Auto-Bypass
> ТЗ for the full phased plan.

### Active design (AmneziaWG AAR + VpnService)
1. **AmneziaWG** = WireGuard + obfuscation headers (`Jc/Jmin/Jmax/S1..S4/H1..H4`)
   that defeat DPI without changing WireGuard's crypto. Same peer compat.
2. **Prebuilt AAR engine** — the app bundles the AmneziaWG Android AAR and drives
   its `VpnService` backend + `org.amnezia.awg.config.Config` / `crypto.KeyPair`
   APIs. No custom wireguard-go build.
3. **Split-tunnel, not all-traffic** — routing is scoped via `IncludedApplications`
   (`one.umbra.app`) + Telegram DC CIDRs, NEVER `0.0.0.0/0` (Phase D). The `.conf`
   is assembled on-device by `org.telegram.umbra.warp.UmbraWarpConfig` (patch 110)
   with the fixed obfuscation contract; secrets are stored in the Android Keystore
   (`UmbraWarpKeyStore`), not plaintext.
4. **On-device WARP self-registration** (Phase C.2, patch 111) mints the client
   key against Cloudflare WARP (`api.cloudflareclient.com`) via OkHttp; a REDACTED
   seed `.conf` is the fallback.
5. **Fallback** — if the tunnel is blocked/unhealthy, degrade gracefully (Phase F);
   never route through an untrusted third-party VPN app.

### Build integration
- Engine: the sha256-pinned `amneziawg-android` AAR. A CI gate
  (`ci/umbra_verify_awg_aar.sh`) hard-fails on any AAR sha256/size/name drift.
- Umbra glue lives under `org/telegram/umbra/warp/` (config assembler + keystore;
  registration client + settings toggle land in patch 111).
- A settings screen (default OFF) toggles the tunnel; all values swappable;
  secrets in Android Keystore.

### Why this satisfies the constraints
- No separate VPN app to install; DPI-resistant (AmneziaWG); split-tunnel (only
  Umbra's traffic); \$0 (Cloudflare WARP free peer). ✅

### Risks / caveats (flagged, not hidden)
- The AAR's `VpnService` DOES surface the system VPN key icon (unlike the old
  netstack idea). Accepted trade-off for reliability + \$0.
- The AAR crypto/config API names are `[UNVERIFIED]` until device-verified in
  patch 111.

## P3 — AI (self-hosted, pluggable)

- Backend: **Ollama** (or llama.cpp / LocalAI) on the *same* Oracle instance,
  reached over the tunnel at `http://10.x.x.x:11434` (tunnel inner address).
- Client: a **Python plugin** (Chaquopy) that adds long-press message actions
  (Summarize / AI reply / Tone check) + semantic search over local history.
- Cloud fallback (Gemini/Groq free tier): **OFF by default**; only explicitly-
  selected non-sensitive text is ever sent. Never whole-chat dumps, never media.

## Server (Oracle Cloud Always Free ARM) — P2/P3, drafted later
- AmneziaWG server on the Always Free ARM VM (or Cloudflare WARP as the free peer).
- Ollama on the same VM, bound to the tunnel interface only (not public).
- Setup scripts will live in `server/` (not created yet).
