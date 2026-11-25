# Running AI Locally: Myths vs. Reality

Running AI Locally: Myths vs. Reality

## Meta
- **Duration:** 30 min
- **Audience:** Students and early builders from McHacks, The AI Collective, and AI Practitioners MTL. Choosing tools for hackathons and projects. They know cloud AI well; local AI is new territory — they suspect it's slow or a toy.
- **Goal:** Convince students that local AI covers 95% of their daily work — big reasoning models AND tiny utility models — on hardware they can actually afford. Leave knowing exactly what to install for their next project.
- **Core message:** You don't need a frontier model or a frontier price tag — 95% of what you do runs locally, fast, on decent hardware.
- **Demo strategy:** Five short live demos, each killing a myth: voice-to-OS (speed/conversational), Panic game (fast + intelligent behavior + OS control), classifier (no LLM needed, runs on CPU), QR code (efficient workflow with lightweight harness), Mario plan (skills own workflows). All ~5 sec each; pre-generated artifacts where generation would be slow. Kill rule: if a demo isn't starting in 10s, skip and describe it.
- **Story arc:** hook / problem / solution / proof / takeaway (customize per talk)


## Beats

## Beat 1: Running AI Locally: Myths vs. Reality
type: story
arc: hook
notes:
* Title + name on screen
* No speech, let it land for 5 seconds

## Beat 2: I'm an ex-CTO, a builder and I'm obsessed with UX
type: personal
arc: hook
notes:
* Ex-CTO
* Builder and serial entrepreneur
* ADHD and obsessed with UX





info:
* Reuse Mirego bio slide (layout: bio, jf-avatar-crop + qr-linkedin)

## Beat 3: What I'm building now
type: story
arc: hook
notes:
* I am deep in AI local
* Rig Stack — local inference, the engine under everything
* Squid OS — the harness that controls my OS
* Run N Gun — a game I'm building to prove it works






visual:
* Inference server — flux style, AI generated (Rig Stack)
* Squid OS logo (reference provided)
* Gun run game hero avatar — screenshot from Panic (reference provided)




info:
* Same 3 images as Terra with subtitles: Rig Stack — 'I built an inference server to empower my OS with local AI' | Squid OS — 'The harness, how I control my OS' | Run N Gun — 'A game I'm building to prove it works'

## Beat 4: What's inside your agent?
type: question
arc: hook
notes:
* Who uses Claude, Codex? Cursor? DeepSeek? Hermes?
* Does anyone know what system prompt they inject?
* Do you know what's happening between your keystroke and the response?





visual:
* AI-generated logo wall — opencode, claude code, deepseek, codex, cursor, pi, hermes — visually attractive, representing the overwhelming offer

## Beat 5: Your harness does 2 jobs
type: story
arc: problem
notes:
* Job 1: manage the execution — tools, MCP, agent management, skills, inference loop
* Job 2: manage the behavior — system prompts, workflows hardcoded in tools
* Today both are stuffed into one product you rent

visual:
* Two columns — Left: image of interconnected pipes and valves (industrial plumbing style, dark background), title "Manage the execution", items: tools · MCP · agents · skills · inference loop | Right: image of a stack of documents with highlighted lines and arrows between them (rulebook/flowchart style, dark background), title "Manage the behavior", items: system prompts · hardcoded workflows · instructions

## Beat 6: The secret cost of your harness and cloud AI
type: claim
arc: problem
notes:
* Just saying hello in Claude Code costs ~50k tokens
* TTFT is a hidden cost most people neglect
* QR code: 5sec / 700 tokens here vs 90sec / 50k on Claude





visual:
* System prompt comparison — Squid OS vs Claude (from Mirego)
* Latency/TTFT — GPT vs Qwen local (from Mirego)



demo:
* Generate a QR code for squid os git repo — 5sec, 700 tokens locally vs 90sec, 50k on Claude


info:
* Same as Terra beat 7 — visuals from Mirego presentation

## Beat 7: Pick your poison
type: claim
arc: problem
notes:
* Let's dig into the cons first — each side eats the other
* Local: model size, context window limits, hardware cost
* Cloud: behavior changes, subscription $$, slow TTFT, unavailability, black box





info:
* Reuse Mirego slide 20 'Local vs Cloud Trade-Offs' (columns layout)

## Beat 8: 95% of what you do daily runs on local AI
type: claim
arc: solution
notes:
* Daily work needs fast inference, not deep reasoning — local wins there
* Experiment without failure anxiety — no token meter running
* Most of the time we iterate, not one-shot — fast efficient model beats slow deep reasoning
* I barely use cloud AI — I can surf an entire month on a GPT Plus plan





visual:
* Two-column task list — Local (95%): architecture, refactor, OS interaction, debug, scripts, skills composition, investigate code | Cloud (5%): deep code reasoning, deep architecture, large refactoring, obscure libraries

## Beat 9: Cloud is not as fast as you think
type: claim
arc: proof
notes:
* TTFT is the hidden tax — you wait 3 to 10 seconds before a single token appears
* 60 tok/s sounds fast until you're iterating 50 times a day
* This is the number local is about to embarrass






visual:
* Two numbers big on screen: '60 tok/s' and '3-10 sec TTFT' — that's the cloud baseline


## Beat 10: Is local for you?
type: question
arc: solution
notes:
* Local AI is way more accessible than you think
* You don't need a software factory — you need an operating layer
* What I'm about to show is too slow and costly to be even interesting with cloud AI
* Some things are simply incontestable for local — voice models and utility models that truly belong on your CPU




visual:
* Second line reveal: 'The answer is simply: yes'


demo:
* Load os-voice skills
* Find the ski cat picture in my download folder and open it

## Beat 11: Where local AI might fall short
type: claim
arc: solution
notes:
* You won't run a fleet of parallel multi-agents — but do you need it?
* You have to learn the harness and build your workflow — local in Claude doesn't work so great (think of PI)
* Learn the foundations — the career ROI is massive





visual:
* Two-panel comparison — Left: Claude logo pointing to a fleet of agent icons (swarm, parallel, rented) | Right: PI logo pointing to interlocking cogs (architecture layer, built by you, deterministic)

## Beat 12: Two types of local AI
type: claim
arc: proof
notes:
* Dense models provide impressive, close-to-frontier lab intelligence locally — they can fit on 32GB VRAM
* Small models can run directly from your laptop — as an example I am running all those models with less than 3GB RAM





visual:
* Two columns — GPU icon (left): Qwen 3.8 27B, Inkling 2 mini 26.4B, Qwen 4 27B (coming) | CPU icon (right): Supertonic 3 ~99M (TTS), Parakeet v3 600M (STT), Qwen 3 1.7B (casual), TEV1 0.8B (classifier) — param counts in accent color


demo:
* Start OS navigation, open Panic game, control avatar: move right 2sec, after 1sec hold space 1sec, then J to shoot 1sec
* Start the demo classifier skill

## Beat 13: On local, options are limited...
type: claim
arc: proof
notes:
* See notes on slide 14







visual:
* Second line reveal: '...but you don't need options when you have Qwen'


info:
* Visual: intelligence index chart — user will provide

## Beat 14: Qwen provides exceptional intelligence for its size
type: claim
arc: proof
notes:
* Open-weight is ~3 months behind frontier models
* Dense models are exceptionally close to frontier
* Qwen 3.8 27B achieves close to Fable 5
* Inkling 2 mini 26.4B (apparently between Qwen 3.8)
* Qwen 4 27B is coming (rumor: close to Opus 5.5)




visual:
* Intelligence vs model size chart — reference: Mirego asset `intelligence-vs-model-size-bg` (copied into this talk as `s14-intelligence-chart`)


info:
* Proof slide for beat 13's claim — the chart shows Qwen sitting far above its size class


## Beat 15: You already have half the stack
type: claim
arc: proof
notes:
* Reasoning runs separate from your workstation
* PS5 still runs useful local AI — 16 tok/s is real
* Mac Studio's 1M context is the wildcard for long-document work
* Utility models: 3GB RAM, your laptop qualifies






visual:
* Table 5 rows (most expensive top): RTX 5090 220tok/s 240k ctx ~$15k | Mac Studio 128GB 25tok/s 1M ctx ~$7k | AMD RX 9700 165tok/s 262k ctx ~$3k | PS5 16tok/s 48k ctx <$1k | Your laptop (desktop icon) — 'runs utilities' 3GB RAM $0

## Beat 16: The VRAM budget
type: claim
arc: proof
notes:
* Your model must fit in memory
* This chart shows how VRAM splits between weights + KV cache




visual:
* VRAM distribution chart (from Mirego, vram-distribution-bg)


info:
* Reuse Mirego slide 21 (single-image, vram-distribution-bg)

## Beat 17: Limited VRAM? We squeeze it in.
type: claim
arc: proof
notes:
* BF16 → NVFP4: half the size, minimal quality loss
* This is how 27B fits in 32GB alongside system RAM




visual:
* Quantization comparison chart (from Mirego, quantization-bf16-nvfp4-bg)


info:
* Reuse Mirego slide 22 (single-image, quantization-bf16-nvfp4-bg)

## Beat 18: How to setup your machine
type: story
arc: proof
notes:
* Pass it in 20 seconds — don't teach, just show
* I'll load this at the end if you want to follow along
* Ollama for classifier + casual language, Hex for STT, one command each





visual:
* Terminal screenshots: ollama install, hex install, TTS install — clean CLI lines

## Beat 19: Lightweight harness beats heavy harness
type: claim
arc: proof
notes:
* Less tools = less confusion for the model = fewer tokens = better behavior
* Your system prompt is a cost — every tool you add taxes every single interaction
* 6 tools did everything I needed (bash, read, write, edit, open, inspect-media)





info:
* Reuse Terra beat 8 slide (row-groups: bash/read/write/edit + open/inspect-media)

## Beat 20: Squeeze max value from a small model
type: claim
arc: proof
notes:
* Use a lightweight harness — less tokens wasted on boilerplate
* Outsource intelligence to deterministic scripts/skills (90% of your workflow in scripts)
* Use casual language + classifier to guide the model — it doesn't need to figure everything out alone





visual:
* Diagram: small model (1.7B) center, surrounded by scripts/skills/classifier feeding focused tasks — vs big model (27B) alone trying to do everything. 'Small + orchestrated > Big + solo'


demo:
* Show me the script name of the QR code skill, very basic just the name of the scripts (QR code part 2 — proves deterministic scripts are predictable, low token, operable by smaller models)

## Beat 21: Build your workflow, not your subscription
type: claim
arc: proof
notes:
* Stop using a coding harness like Claude — it burns tokens and limits your AI
* Build your workflow as a skill — save tokens, more efficient
* Size it to your need — not a one-size-fits-all subscription
* One prompt, 32 tool calls, ~10k tokens — full game plan. Versus 50k+ on Claude just to say hello





demo:
* I generated a plan for a Mario Bros One clone game in HTML games. Please open it.


info:
* Reuse Mirego slide 35 (row-groups, Plan → Code Tasks)

## Beat 22: Local AI is...
type: transition
arc: takeaway
notes:
* One line at a time, no explanation — let them land
* The list IS the slide
* 'Fun!' in gold as the last hit





visual:
* Row-groups reveal, one at a time: Accessible → Fast → Yours → 'Intelligence on GPU, new superpowers on CPU' → Fun! (gold)


info:
* Reuse Mirego slide 46 layout (row-groups, bigtitle style, step reveal)

## Beat 23: Now go break something local. It's free.
type: transition
arc: takeaway
notes:
* QR codes: Squid-OS repo, Rig-Stack repo, LinkedIn
* Setup instructions loaded here if they want to follow along




info:
* Reuse Mirego/Terra final slide (columns: 3 QR codes — squid-os, rig-stack, linkedin)

