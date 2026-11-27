# Your Harness Doesn't Need to Be Smart

## Meta
- **Duration:** 10 min
- **Audience:** 30 seasoned CTOs integrating AI agents in teams. They've shipped solo with AI — the question is organizational: how do agents fit where multiple humans collaborate?
- **Goal:** Make them think: local AI + minimal harness = powerful workflows at near-zero token cost, instead of depending on cloud AI and hardcoded harnesses. Sensitize that simple local workflows are more powerful than they expect.
- **Core message:** Everyone customizes inside their AI harness — but the harness is the wrong place. I built my own minimal one that controls my actual environment, and it runs 95% on my own hardware with minimal token consumption.
- **Demo strategy:** Webcam proves open+inspect-media (vision). Voice proves OS control without leaving workflow. 100ms/220tok sets up speed.
- **Story arc:** hook: poll personal vs coding agent / problem: harness owns workflow, no transparency, secret cost / solution: built my own, less is more, skills own workflows / proof: 100ms local, webcam vision, voice OS control / takeaway: 95% local

## Beats

## Beat 1: Your Harness Doesn't Need to Be Smart
type: story
arc: hook
notes:
* Title + name on screen
* No speech, just let it land for 5 seconds

## Beat 2: I'm an ex-CTO, a builder and I'm obsessed with UX
type: personal
arc: hook
notes:
* Ex-CTO
* Builder and serial entrepreneur
* ADHD and obsessed with UX

## Beat 3: What I'm building
type: story
arc: hook
notes:
* Rig Stack — my own inference server, control inference with peace of mind
* Squid OS — harness to control my OS efficiently
* Run N Gun game — a project I could never have afforded before AI (lack of time)

visual:
* Inference server — flux style, AI generated (Rig Stack)
* Squid OS logo (reference provided)
* Gun run game hero avatar — screenshot from Panic (reference provided)

info:
* Will provide squid-os logo + game hero avatar as reference for AI generation
* Subtitles under each image: Rig Stack — 'I built an inference server to empower my OS with local AI' | Squid OS — 'The harness, how I control my OS' | Run N Gun — 'A game I'm building to prove it works'

## Beat 4: Personal vs Coding Agent?
type: question
arc: hook
notes:
* Who uses Claude, Codex?
* Who's still on Cursor?
* Anyone on DeepSeek?
* Anyone on Hermes?
* Does anyone wonder what makes the distinction?

visual:
* AI-generated logo wall — opencode, claude code, deepseek, codex, cursor, pi, hermes — visually attractive, representing the overwhelming offer

## Beat 5: Your harness does 2 jobs
type: claim
arc: problem
notes:
* Loop — responsible for inference execution and resilience
* Workflow — manage the workflows and how the agent behaves
* Today both are stuffed into one product you rent

visual:
* Manage the loop — tools, MCP, agents, skills, inference loop (s6-execution)
* Manage the workflow — system prompts, hardcoded workflows, instructions (s6-behavior)

info:
* Reuse Mirego slide 5 (columns: 2 images + subtext)

## Beat 6: We're customizing in the wrong place
type: claim
arc: problem
notes:
* We customize inside the harness
* It can do anything in your OS
* Harness stays thin, controls the outside (dip)

visual:
* Internal workflow representation — things happening inside the harness, cramped and crowded
* Outside workflow — harness centered, clearly controlling flow of lines outside (image, code, video, network)

## Beat 7: The secret cost of your harness and cloud AI
type: claim
arc: problem
notes:
* Just saying hello in Claude Code costs ~50k tokens
* TTFT is a hidden cost most people neglect
* QR code: 5sec / 700 tokens here vs 90sec / 50k on Claude

visual:
* Two columns (80% width, 1:2.5 ratio)
* Left "Token Tax" — system prompt token count comparison (s6-tokens)
* Right "Latency / Inference Speed Cost" — GPT-5.6-sol vs Qwen local TTFT/speed (s6-latency)

demo:
* Generate a QR code for squid os git repo — 5sec, 700 tokens locally vs 90sec, 50k on Claude

info:
* Visuals from Mirego presentation (system prompt comparison, TTFT chart)
## Beat 8: I can't delegate my OS to a cloud AI
type: story
arc: problem
notes:
* Lack of transparency
* Behavior changes all the time
* Can't YOLO with cloud AI
* I wanted to learn — I made many discoveries

## Beat 9: Less is more
type: claim
arc: solution
notes:
* bash, read, write, edit — all it needs to code
* open + inspect-media — changes your entire OS experience
* I can access and inspect any type of file on the OS

demo:
* In download folder, find an image of ski cat, open it please
* Take a picture with the webcam, open it and tell me what you see

info:
* Reuse Mirego slide 34 (row-groups) with twist: open + inspect-media on second line

## Beat 10: Workflows live in skills, not the harness
type: claim
arc: solution
notes:
* Workflow should not be hardcoded in the harness
* Skills own the workflows
* One very strong skill can replace a whole coding harness
* One prompt, 32 tool calls, ~10k tokens — full game plan. Versus 50k+ on Claude just to say hello

info:
* Reuse Mirego slide 35 (row-groups, Plan → Code Tasks)

demo:
* I generated a plan for a Mario Bros One clone game in HTML games. Please open it. (plan pre-generated — opening takes ~5 sec, live generation would take ~1 min)


## Beat 11: Your Dream Harness with 3 Skills
type: claim
arc: solution
notes:
* skill-builder — a good skill builder that creates skills and converts to CLI
* agent-builder — scope and reduce the responsibility of groups of skills
* factory-builder — build the whole backbone of your factory (more than software factory)

info:
* Reuse Mirego slide 36 (columns: 3 meta-skills + example agent YAML)
* Will rename system-builder → factory-builder on the slide

## Beat 12: I work without leaving the workflow
type: claim
arc: proof
notes:
* Added voice and speech as a direct interface to the harness
* I can do my workflow without leaving them
* I can always jump back to harness when I want full visibility on steps took

demo:
* Start OS navigation, open Panic game, control avatar: move right 2sec, after 1sec hold space 1sec, then J to shoot 1sec
* Find Balthazar assets in Petal Panic, find a picture of the tiger crouching and shooting on the first frame, do a copy in tmp and open it, now copy it 4 times 2 row by 2 col and recolor the orange fur to red green yellow and purple

info:
* Will provide raw image for visual
* squid-companion speaks via watch and iphone

## Beat 13: The whole stack, running 95% local
type: claim
arc: proof
notes:
* 100ms / 220tok on 5090 + Qwen 3.8 27b
* STT and TTS models both under 100M parameters — run on the same GPU
* 95% is local inference, use a 0 account for the big engineering deep debug



visual:
* Basic flow chart — rigstack → squid-os (tray → sponge/STT → local socket → squid-tts)


info:
* Need to look at the stack to understand organization for the flow chart
* Keep it very basic — server: rigstack → host: squid-os (tray → harness sponge (stt) → local socket to squid | squid-os → call squid-tts to speak)

## Beat 14: Your harness doesn't need to be smart. Your workflows and interfaces yes.
type: transition
arc: takeaway
notes:
* QR codes: Squid-OS repo, Rig-Stack repo, LinkedIn
* Callback to the title — the harness is thin, the workflows are where the power is




info:
* Reuse Mirego final slide (columns: 3 QR codes — squid-os, rig-stack, linkedin)

