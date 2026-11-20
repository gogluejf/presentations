# GenAI Mirego — Speaker Notes

**Slide 1. Going down the Local AI Rabbit Hole**
- Welcome, I'm [name]
- Today: how I went from cloud-dependent to running frontier-level AI on my desk
- ▶ 1. mouse-paint "hello" — the OS paints with your cursor

**Slide 2. My Background**
- Tech Advisor, Former CTO, Builder, Entrepreneur, OSS Enthusiast
- QR → LinkedIn if you want to connect after

**Slide 3. I Left a CTO Role**
- Left to explore AI full time
- Not a hobby — this is the job now

**Slide 4. My Motivation for Local AI**
- Love OSS, hate vendor lock-in
- Find labs irresponsible (data, pricing, availability)
- Agenda: My Journey → Why Local AI → Superpowerize your OS

**Slide 5. Token Inflation**
- Vibe Code generate Slop Code, context keeps growing
- Models keep growing, Labs buy more hardware
- The cycle: bigger model → more tokens → more cost → need bigger GPU
- This chart shows the spiral

**Slide 6. Why We Love Coding So Much**
- Dopamine hit every time code works
- It's tangible feedback — instant reward loop

**Slide 7. Why Vibe Coding Is Addictive**
- You prompt, it builds, you feel like a wizard
- But... you're waiting 40 seconds per response
- That wait kills the flow state

**Slide 8. Once Local, There Is No Way Back**
- Ferrari vs bus analogy
- ~200 tok/s local vs 70 tok/s cloud
- The dopamine loop only works if the car is fast

**Slide 9. Down the AI Rabbit Hole**
- Once you go local, you can't go back
- Every layer becomes interesting: quantization, scheduling, VRAM

**Slide 10. I Bought an RTX 5090**
- $2k card, 32GB VRAM
- Photo of the actual setup on my desk

**Slide 11. I Let Claude Build My AI Server**
- I didn't write this by hand — Claude did
- Meta: using cloud AI to build the tool that runs local AI

**Slide 12. So I Built Rig-Stack**
- Diagram: scheduler + inference server + model manager
- ▶ 1. rig-stack status
- ▶ 2. rig-stack help

**Slide 13. I Cut the Cloud, Wired My Rig In**
- Goal: observe the inference
- Qwen was not so good in claude.

**Slide 14. I Gave Tools, It Became Self-Aware**
- The agent can see its own file system
- It listed its own root folder — no prompt engineering, just tools

**Slide 15. I Started Experimenting**
- start to experiment what it could do at os level
- 

**Slide 16. I Replaced the Harness**
- The OS fixes its own config, restarts services
- Closed loop: AI operates the machine it runs on

**Slide 17. My AI Maintains My AI**
- Monitors GPU temp, restarts inference if it dies
- No human in the loop for routine ops

**Slide 18. Software AI Architecture Vision**
- Where this is heading: AI as OS citizen, not app
- Every process visible, every action auditable
- Conclusion of my journey — this is the vision I'm building toward

**Slide 19. I Stopped Renting My Intelligence**
- Transition into Why Local AI
- Cloud is leasing your brain — behavior changes, subscription $$, black box
- Local means you own the model, the hardware, the data
- The next section proves it's viable


**Slide 20. Local vs Cloud Trade-Offs**
- Local wins: models, concurrency, context, hardware $$
- Cloud wins: behavior changes, subscription $$, speed (sometimes), availability
- Honest comparison, not fanboy

**Slide 21. Limited by RAM and VRAM**
- Your model must fit in memory
- This chart shows how VRAM splits between weights + KV cache

**Slide 22. Quantization Makes It Fit**
- BF16 → NVFP4: half the size, minimal quality loss
- This is how 27B fits in 32GB alongside system RAM

**Slide 23. The Myth: “Local AI Is a Toy”**
- "Aug 14: Qwen 3.8 27B released — approximately as good as Fable 5"
- WebDev: Fable 5 = 1629, GPT 5.6 = 1617, Qwen 27B = 1594
- 35 elo apart is a coin flip — same skill tier
- ▶ 1. open lmarena leaderboard live

**Slide 24. Qwen 3.8 27B vs Large Models**
- Intelligence vs model size chart
- The curve flattens — 27B gets you 90% of the way

**Slide 25. Performance and Latency**
- GPT 5.6: ~70 tok/s, ~8s TTFT
- Qwen 27B local: ~200 tok/s, ~150ms TTFT
- ▶ 1. open skill-scope session

**Slide 26. How Long to Generate a QR Code?**
- ▶ 1. QR with GPT 5.6 (wait...)
- ▶ 2. QR with Qwen (instant)
- ▶ 3. show stats

**Slide 27. ⚡ Ninfer is a Beast!**
- From-scratch C++/CUDA inference engine, one RTX 5090
- ~200 tok/s, 240k context, 2 max concurrency, ~150ms TTFT

**Slide 28. 💤 Where Hours Go**
- Chart: ChatGPT 5.6 = 1h 20m total (52% waiting!) vs Qwen 27B = 16m 34s (9% waiting)
- The killer stat: 42 minutes in queue vs 1.5 minutes
- For repetitive workloads, local eliminates the tax entirely

**Slide 29. RTX 5090 Price Trajectory**
- Price is inflating
- Sharp bust with the release of Qwen in August

**Slide 30. Alternatives to the RTX 5090**
- Mac M5: slower but larger unified memory
- RTX 5090: dense + fast (my pick)
- RTX 6000: very large context + 15% more speed

**Slide 31. Stop Prompting. Start Operating.**
- Transition into Batch 3
- We've shown why local AI is fast and powerful
- Now: what can you actually DO with it? Your OS becomes a superpower

**Slide 32. Sometimes Less Is More**
- Login filler expert vs foobar expert
- Smaller focused model beats generalist for narrow tasks

**Slide 33. Keeping the System Prompt Basic**
- Initial token count matters — every token is latency
- Lean prompt = faster first response

**Slide 34. Fewer Tools Are Better**
- 5 tools: bash, read, write, edit, open
- ▶ 1. open galaga with minimal toolset

**Slide 35. Everything Is a Skill**
- Why Limiting to Plan → Code | Task ?
- Skill unload your prompt
- ▶ 1. plan fibonacci with @skill:plan-generator + @skill:task-executor

**Slide 36. Your Dream Harness with 3 Skills**
- skill-builder, agent-builder, system-builder
- The meta-skills that build your entire harness
- ▶ 1. hello-world skill
- ▶ 2. trader agent YAML

**Slide 37. System-Builder**
- Flow diagram: spec → scaffold → test → ship
- The meta-skill that builds other systems

**Slide 38. Deterministic = Fast + Predictable**
- Tetris blocks: same input → same output every time
- ▶ 1. build tetris
- ▶ 2. alter block colors

**Slide 39. Can It Actually Code?**
- Proof it's not just a chatbot
- ▶ 1. edit squid-os source live
- ▶ 2. super mario plan
- ▶ 3. open code in VS Code



**Slide 40. Giving Eyes to Your OS**
- Screenshot windows, read screens, find elements
- ▶ 1. banana webcam
- ▶ 2. see yourself
- ▶ 3. slice dopamine img
- ▶ 4. find cat gallery
- ▶ 5. analyze video

**Slide 41. Extending Your OS**
- Right-click in Nautilus → AI actions
- ▶ 1. nautilus right-click
- ▶ 2. duplicate image
- ▶ 3. split image

**Slide 42. Squid Is Self-Aware of Its Environment**
- Knows where settings are, what's running, what changed
- ▶ 1. open settings
- ▶ 2. show env locations

**Slide 43. Git Everywhere**
- Memory, skills, configs — all versioned
- Rollback is one command

**Slide 44. Observability Is Mandatory**
- Context distribution chart: where your tokens actually go
- ▶ 1. open fix-tokens session analytics

**Slide 45. File Compaction**
- Long sessions bloat context → compact automatically
- ▶ 1. open skill-scope session showing compaction

**Slide 46. Local AI Is**
- "Local AI is" (dim) then: Powerful · Light-Speed Fast · OS Superpowers · Observable · Fun! (gold)
- One line at a time, no title — the list IS the slide

**Slide 47. Stop Renting. Join the Rabbit Hole.**
- QR codes: Squid-OS repo, Rig-Stack repo, LinkedIn
- "Go build your own rabbit hole"
