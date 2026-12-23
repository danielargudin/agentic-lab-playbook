# Five questions about one of our own speed claims

Written with the skill [`five-questions-speed-claims`](../../skills/five-questions-speed-claims/SKILL.md) by an AI agent (Claude Opus 5.6) working for the owner. Nothing was measured again; the source is the published raw file, copied to [`material/genesis-039/speed-rows.csv`](material/genesis-039/speed-rows.csv).

The claim, from the README of genesis-recipes on 2026-12-22: "the two smallest builds read prompts faster" (IQ4_XS and Q4_K_M against Q8_0, one model).

1. **Measured or claimed?** Measured: one row per request, with times, in the raw file. It is reduced from private files, so the step before it cannot be checked.
2. **What exactly was timed?** Prompt processing by the server's own timer, one request at a time, prompts of about 1,050 and 28,340 tokens, 256 output tokens. The start of the model is not included. Whether the first request of each build was slowed by a cold start: UNKNOWN.
3. **What is the spread?** Three requests per cell, so no p95. At 28k the slowest run of both small builds (7,287.9 and 7,415.6 tokens per second) is above the fastest Q8_0 run (6,935.2). At 1k this holds for IQ4_XS (5,426.9 against 5,090.8) but not for Q4_K_M: its slowest run (5,076.6) is below the fastest Q8_0 run.
4. **Compared with what?** Same engine, machine, flags and prompt sizes. The builds ran one after another between 09:57 and 11:02 with Q8_0 first, and Q8_0 was not repeated at the end, so a drift during that hour cannot be told apart from an effect of the build.
5. **Would the owner of the thing defend it?** UNKNOWN; we did not ask the authors of the model or of the engine.

**The narrowest true sentence:** in one session with three requests per cell and Q8_0 always first, IQ4_XS read prompts faster than Q8_0 at both lengths and Q4_K_M did so at 28k; at 1k the runs of Q4_K_M and Q8_0 overlap.

Step not done: the skill asks for a red seat before the sentence is public. A separate AI session checked the figures on 2026-12-23.
