# Architecture

## Patch layers

See `patches/README.md` for the L0–L6 layering. Key principle: every feature is
a thin, revertible patch + a settings toggle. Nothing is hard-coded.

## P2 — Built-in tunnel (no system VPN, no third-party proxy)

### The problem
- Plain WireGuard is DPI-detected and blocked in Russia.
- `VpnService` shows the system VPN key icon and routes ALL app traffic — not
  what we want (we want *only this client*), and it requires a system permission
  prompt.

### The solution (confirmed design)
1. **AmneziaWG** = WireGuard + obfuscation headers (`Jc/Jmin/Jmax/S1/S2/H1/H2`)
   that defeat DPI without changing WireGuard's crypto. Same peer compat.
2. **wireguard-go in gVisor netstack mode** — the Go userspace WireGuard
   implementation can run *without* a kernel TUN by using gVisor's in-process
   TCP/IP stack. No `VpnService`, no system TUN, no VPN icon, no permission.
3. **Local SOCKS5 front-end** — a tiny SOCKS5 server (e.g. `armon/go-socks5`)
   bound to `127.0.0.1:1080` dials outbound *through* the wireguard-go netstack.
4. **Telegram's native SOCKS5 proxy setting** is set (programmatically, in
   `SharedConfig`/`ProxyRotater`) to `127.0.0.1:1080`. Telegram already speaks
   SOCKS5 natively — this is the cleanest hook point. All of the client's
   traffic to Telegram DCs now flows:
   `Telegram → 127.0.0.1:1080 (SOCKS5) → wireguard-go netstack → AmneziaWG → your Oracle server → Telegram DC`.
5. **Fallback** — if the tunnel is blocked/unhealthy, switch the SOCKS5 setting
   to your own MTProto proxy (or a public MTProto proxy you trust) — never a
   third-party VPN app.

### Build integration (P2, not in STEP 0)
- Add a `tunnel/` Gradle module (or prebuilt `.aar`/`.so`) containing:
  - `libwg.so` built from `WireGuard/wireguard-go` + AmneziaWG's `conn` patch,
    cross-compiled for `arm64-v8a`/`armeabi-v7a`/`x86_64` via `gomobile bind`
    or a plain CGO `.so` + JNI.
  - A Kotlin `TunnelController` that starts/stops the netstack + SOCKS5 listener.
- A settings screen: endpoint, pubkey, preshared key, AmneziaWG params, SOCKS5
  port, MTProto fallback list. All values swappable. Secrets stored in Android
  Keystore, not plaintext.

### Why this satisfies your constraints
- No separate VPN app. ✅
- No third-party proxy as primary path (your own Oracle server is primary). ✅
- No system VPN icon (no `VpnService`). ✅
- DPI-resistant (AmneziaWG). ✅
- $0 (Oracle Cloud Always Free ARM). ✅

### Risks / caveats (flagged, not hidden)
- gVisor netstack adds CPU overhead; fine for a single chat client.
- Building `wireguard-go` for Android with the AmneziaWG patch is the hardest
  part of the whole project. `[UNVERIFIED]` until we build it.
- UDP-through-SOCKS: Telegram uses TCP for MTProto over SOCKS5 by default, so
  this is fine; we lose UDP transport speed (acceptable).

## P3 — AI (self-hosted, pluggable)

- Backend: **Ollama** (or llama.cpp / LocalAI) on the *same* Oracle instance,
  reached over the tunnel at `http://10.x.x.x:11434` (tunnel inner address).
- Client: a **Python plugin** (Chaquopy) that:
  - Adds long-press message actions: **Summarize / AI reply / Tone check**.
  - Runs **semantic search** over your local message history (AyuGram's local DB)
    via a local embeddings model (Ollama `nomic-embed-text` or small on-device).
- Cloud fallback (Gemini/Groq free tier): **OFF by default**. When the user
  enables it per-action, only the explicitly-selected non-sensitive text is sent.
  Never whole-chat dumps, never media.

## Server (Oracle Cloud Always Free ARM) — P2/P3, drafted later
- AmneziaWG server (`amneziawg-go` or `awg-easy`) on the Always Free ARM VM.
- Ollama on the same VM, bound to the tunnel interface only (not public).
- Setup scripts will live in `server/` (not created in STEP 0).
