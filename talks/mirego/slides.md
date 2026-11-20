# GenAI Mirego — Slides

All images in: `~/Documents/squid-os-mirego/presentation-artifacts/`

| # | Title | Image | On-Slide Text | Demo | Cue |
|---|-------|-------|---------------|------|-----|
| 0 | — | `squid-logo.png` | — | — | |
| 1 | Going down the Local AI Rabbit Hole | `squid-logo.png` | — | 1. mouse-paint hello | |
| 2 | My Background | `jf-avatar-crop.png` · `qr-linkedin.png` | — Tech Advisor · — Former CTO · — Builder · — Entrepreneur · — OSS Enthusiast · — UX OCD | — | |
| 3 | I Left a CTO Role | — | "I left my CTO role" / "…to explore AI full time" (gold) | — | fragment: line 1 first, then line 2 on keypress |
| 4 | My Motivation for Local AI | — | Col 1: — Love OSS · — Hate vendor lock-in · — Find labs irresponsible / Col 2 (agenda): My Journey · Why Local AI · Superpowerize your OS | — | fragment: col 2 (agenda) appears on keypress |
| 5 | Token Inflation | `token-maximalist-cycle.png` | — | — | |
| 6 | Why We Love Coding So Much | `dopamine-code.png` | — | — | |
| 7 | Why Vibe Coding Is Addictive | `dopamine-prompt-super.png` | — | — | |
| 8 | Once Local, There Is No Way Back | `dopamine-prompt-ferrari.png` | — | — | |
| 9 | Down the AI Rabbit Hole | `rabbit-hole.png` | — | — | |
| 10 | I Bought an RTX 5090 | `workstation-setup-bg.png` | — | — | L4 full-bleed, title bottom-left over image |
| 11 | I Let Claude Build My AI Server | `claude-builds-rigstack.png` | — | — | |
| 12 | So I Built Rig-Stack | `rigstack-components.png` | *(diagram only)* | 1. rig status · 2. rig status --ninfer | |
| 13 | I Cut the Cloud, Wired My Rig In | `tui-chat-build.png` | — | — | |
| 14 | I Gave Tools, It Became Self-Aware | `root-folder-listing.png` | — | — | |
| 15 | I Started Experimenting | — | "I started experimenting" (title) / "Observability is the foundation to scale your system" (gold) | 1. inspect ski-cat image · 2. open galaga game | fragment: gold line appears on keypress |
| 16 | I Replaced the Harness | `squid-operates-os.png` | — | — | |
| 17 | My AI Maintains My AI | `squid-maintains-rigstack.png` | — | — | |
| 18 | Software AI Architecture Vision | `ai-arch-inference-server.png` · `ai-arch-harness-runtime.png` · `ai-arch-business-data.png` | — | — | fragment: 3 images appear one at a time (left→right) |
| 19 | I Stopped Renting My Intelligence | — | "I stopped renting my intelligence." (auto-fade) / "…Started owning it." (gold) | — | fragment: gold line on keypress |
| 20 | Local vs Cloud Trade-Offs | — | **Local:** Models · Concurrency · Context window · Hardware $$ / **Cloud:** Behavior changes · Subscription $$ · Slow · Unavailability · Black box | — | |
| 21 | Limited by RAM and VRAM | `vram-distribution.png` | — | — | |
| 22 | Quantization Makes It Fit | `quantization-bf16-nvfp4.png` | — | — | |
| 23 | The Myth: “Local AI Is a Toy” | — | "🎁 Aug 14 🎁" / "Alibaba shipped Qwen 3.8 27B" / "just a little bit behind Fable 5 ♘♞" (gold) | 1. open lmarena leaderboard | fragment: 3 lines appear one at a time |
| 24 | Qwen 3.8 27B vs Large Models | `intelligence-vs-model-size.png` | — | — | |
| 25 | Performance and Latency | — | Col 1 (GPT 5.6 Cloud): ~70 tok/s · ~8s TTFT / Col 2 (Qwen 3.8 27B Local): ~200 tok/s · ~150ms TTFT | 1. open skill-scope session | |
| 26 | How Long to Generate a QR Code? | `qr-code-generation-time.png` | — | 1. QR with GPT 5.6 · 2. QR with Qwen · 3. show stats | fragment: image appears on keypress |
| 27 | ⚡ Ninfer is a Beast! | — | Col 1: "A from-scratch C++/CUDA inference engine. One GPU, no cluster, no cloud." / Col 2: ~200 tok/s · 240k context · 2 max concurrency · ~150ms TTFT (bullets) | — | |
| 28 | 💤 Where Hours Go | `waiting-vs-execution-time.png` | — | — | |
| 29 | RTX 5090 Price Trajectory | `rtx-5090-price-trajectory.png` | — | — | |
| 30 | Alternatives to the RTX 5090 | `mac-m5.png` · `rtx-5090.png` · `rtx-6000-pro.png` | Col 1 (Mac M5): logo + 512GB unified · Slower, larger models / Col 2 (RTX 5090): logo + 32GB VRAM · Dense + fast / Col 3 (RTX 6000 Pro): logo + 96GB VRAM · Very large context + 15% speed | — | three columns, each with its logo above the kicker |
| 31 | Stop Prompting. Start Operating. | — | "Stop Prompting." (auto-fade) / "Start Operating." (gold) | — | fragment: gold line on keypress |
| 32 | Sometimes Less Is More | `login-filler-expert.png` · `foobar-expert.png` | — | — | extract key text from images as on-slide content |
| 33 | Keeping the System Prompt Basic | `initial-token-count.png` | — | — | |
| 34 | Fewer Tools Are Better | — | `@tool:bash` · `@tool:read` · `@tool:write` · `@tool:edit` → code + operate / `@tool:open` → changes your entire OS interaction | 1. open @tool:open source in VS Code | fragment: 4 tools first, then `open` separate |
| 35 | Everything Is a Skill | — | Plan → Code Tasks / ⚡ `@skill:plan-generator` + ⚡ `@skill:task-executor` | 1. fibonacci plan in tmp | |
| 36 | Your Dream Harness with 3 Skills | — | ⚡ `@skill:skill-builder` · 🧠 `@skill:agent-builder` · ⚡ `@skill:system-builder` | 1. build hello-gen-ai-mtl skill | two-column: left = 3 skills, right = `<pre><code>` from `~/.config/squid-os/agents/trader/agent.yaml` |
| 37 | System-Builder | `system-builder-flow.png` | — | — | |
| 38 | Deterministic = Fast + Predictable | `tetris-blocks.png` | — | 1. build tetris · 2. alter block colors | |
| 39 | Can It Actually Code? | `squid-coding-logo.png` · `super-mario-plan.png` | Col 1: "Let's alter squid-os" / Col 2: "But complex apps require more planning?" | 1. rainbow squid logo live · 2. mario bros plan | fragment: col 1 first, col 2 after |
| 40 | Giving Eyes to Your OS | — | `@skill:os-vision` + `@tool:inspect_media` is a game changer | 1. banana webcam · 2. what text in image [paste] · 3. see yourself · 4. slice dopamine img · 5. find cat gallery | |
| 41 | Extending Your OS | — | "Your harness, woven into the OS" (woven into the OS = gold) | 1. nautilus right-click · 2. duplicate image · 3. split image | |
| 42 | Squid Is Self-Aware of Its Environment | — | — | 1. open settings · 2. start chat analytics, show current session | `<pre><code>` — find env block from a session log in `~/.config/squid-os/sessions/` |
| 43 | Git Everywhere | — | — | 1. show projects · 2. change directory · 3. git log workflow | |
| 44 | Observability Is Mandatory | `context-distribution.png` | — | 1. open fix-tokens session | screenshot static |
| 45 | File Compaction | `file-compaction.png` | — | 1. open skill-scope session | |
| 46 | Local AI Is | — | "Local AI is" (dim) / Powerful / Light-Speed Fast / OS Superpowers / Observable / Fun! (gold) | — | fragment: 1 line at a time |
| 47 | Stop Renting. Join the Rabbit Hole. | `qr-squid-os.png` · `qr-rig-stack.png` · `qr-linkedin.png` | — | — | |
