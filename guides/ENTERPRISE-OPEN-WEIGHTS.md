# Evaluating an enterprise open-weight model: a checklist (worked example: Amazon Ergo)

Purpose: give an organisation a fair, evidence-first way to decide whether to self-host, use through a
managed service, or skip an open-weight model. Amazon Ergo is the worked example because it is new and
large. Nothing here is an endorsement or a criticism of it. Vendor claims are quoted as claims.

Facts below were read from the two public pages on 2026-12-10 and **must be re-checked before you rely on them**:
- https://techcrunch.com/2026/12/01/amazon-releases-its-first-open-weight-model-ergo-to-protect-enterprise-exhaust/
- https://aws.amazon.com/products/ergo/

## 0. What the public sources say (unverified by us)

| Item | What was published | Source | Our status |
|---|---|---|---|
| Release | 2026-12-01; Amazon's first internally developed open-weight model | TechCrunch | not independently verified |
| Size | 1.1T total parameters; 55B active per token (mixture of experts) | AWS product page (TechCrunch gives only 1.1T) | not verified |
| Context | 1M tokens, 128K max output | AWS page | not verified |
| Licence | "Amazon Ergo Open-Weights License" for the Hugging Face weights, with an Acceptable Use Policy; Bedrock use falls under the AWS Customer Agreement and Service Terms. The page says commercial use is allowed under the AUP and that a separate agreement is needed only for Model-as-a-Service offerings above a stated combined gross revenue threshold | AWS page | **read the licence text yourself**; we have not |
| Availability | Hugging Face weights (repo name given on the AWS page), Amazon Bedrock, SageMaker AI for customization | AWS page | not verified |
| Self-hosting | "SGLang and vLLM" named for running the weights outside AWS; TechCrunch says ease of self-hosting is unclear at first | both | [VERIFY: engine versions, supported precisions, recipe] |
| Weight precision released | not stated on the pages we read | n/a | [VERIFY: check the model card file list] |
| Benchmarks | Vendor-reported on coding benchmarks (some public, some internal to the vendor), ranked "first among U.S. open-weight models"; underlying scores and comparison models not published on the page | AWS page | **self-reported, unverified by us; treat as marketing until reproduced** |
| Data handling on Bedrock | zero data retention, no use of customer data for training, IP indemnification stated | AWS page | contractual terms, read them |

Do not copy vendor prices or speeds into your decision. Fill the worksheet in section 5 with current quotes.

## 1. Control and data residency

Ask, per deployment option (managed API, self-hosted in your cloud account, self-hosted on-prem):
- Where do prompts, outputs, logs and embeddings physically sit? Which region, which legal entity can be compelled?
- Who can read them (operator access, support staff, subprocessors)? Is that contractual or architectural?
- Is any of it retained, and for how long? Can you prove deletion?
- Can you run fully air-gapped? (Weights plus inference engine plus your own tokenizer files and no phone-home telemetry.
  Test by blocking egress and starting the server.)
- Who patches the inference stack and how fast (engine CVEs, CUDA/driver updates)?
- A managed endpoint gives you less hardware to run and more terms to trust. Self-hosting gives you control and
  all the operations burden. Neither is "more secure" by default.

## 2. What "open" does and does not include

| Typically included | Often not included |
|---|---|
| Model weights (maybe several precisions) | Training data and its provenance |
| Tokenizer, config, chat template | Training code and recipes, RL environments |
| Model card, licence text | Safety/eval data, reward models |
| Reference serving instructions | Fine-tuning recipes that reproduce the vendor's result |
| | Right to publish derivatives, or to use outputs to train competing models (check) |
| | Indemnity (usually only on the managed service) |

"Open weights" is not "open source" in the OSI sense when the licence restricts use. You can inspect and run it; you
usually cannot rebuild it, and you inherit whatever the training data brought with it.

## 3. Read the licence (checklist)

Get the exact text for the exact revision you will deploy. Have counsel read it; this list is for the engineers' first pass.
- Permitted use: commercial? internal only? hosted for third parties ("Model-as-a-Service")? Any revenue or user threshold?
- Acceptable-use policy: incorporated by reference? Can the vendor change it later and does the change bind existing copies?
- Derivatives: may you fine-tune, quantize, merge, distil? Publish them? Must they carry the same licence or a name prefix?
- Output restrictions: training other models on outputs; attribution/"Built with" requirements.
- Termination: what ends your right to use, and what must you delete?
- Indemnity and warranty: none for self-hosted weights unless stated.
- Export control and sanctions clauses; geographic limits.
- Governing law and venue.
- Gated download terms on the hosting site (accepting them is a legal act by a named account: decide who clicks).
- Does the licence differ between the HF weights and the managed service? (Here the AWS page says yes.)

## 4. Hosting options and hardware reality

Weights memory is parameters times bytes per weight. For a mixture-of-experts model **all** experts must be resident
(or paged from RAM/disk at a large speed cost); active parameters cut compute per token, not memory.

Arithmetic for 1.1T total parameters (1,100 B), using `tools/vram_calc.py` conventions
(GB = 10^9 bytes; x1.15 for runtime buffers; this is before KV cache, which for a 1M-token window can be large and
depends on a layer/head shape we have not verified):

| Format | Weights | x1.15 | 80 GB GPUs | 96 GB GPUs | 141 GB GPUs |
|---|---|---|---|---|---|
| BF16 / FP16 (16 bit) | 2,200 GB | 2,530 GB | 32 | 27 | 18 |
| FP8 (8 bit) | 1,100 GB | 1,265 GB | 16 | 14 | 9 |
| ~4.9 bpw (Q4_K_M-like; not an official release format) | 672 GB | 773 GB | 10 | 9 | 6 |

Reading it:
- FP8 weights alone (1,100 GB) already fill an 8-GPU node of 141 GB cards (1,128 GB), leaving essentially no KV cache.
  Realistically that is two 8-GPU nodes, i.e. multi-node serving (tensor parallel inside a node, pipeline parallel across
  nodes, per vLLM's parallelism docs), with fast interconnect between nodes.
- 16-bit does not fit on any single current node.
- A 4-bit-class quantization could fit one large 8-GPU node, but quality loss on a coding/tool-use model of this kind
  is something you must measure, and a 4-bit build may not be offered or licensed for redistribution.
- A single workstation with 2 x 96 GB (192 GB) cannot hold this model at any common precision. Check the vendor's
  smaller sibling models, if any, for that class of hardware.
- Active parameters (55B) mean per-token compute resembles a mid-size dense model once everything is resident, so throughput
  per node can be good; the entry price is memory.
- Add: interconnect (NVLink/InfiniBand vs PCIe), power and cooling, spare capacity for failure and rolling upgrades,
  a staging environment for model upgrades, and the engineers to run it.

Options to compare:
1. **Managed endpoint** (for example Bedrock): no hardware; per-token cost; vendor terms; limited tuning of the serving stack.
2. **Self-host in a cloud account** on rented GPUs: capital-light; you own the stack; pay for idle capacity; same residency
   questions as any cloud.
3. **Self-host on-prem**: strongest control; longest lead time; you own power, failures, upgrades.
4. **Do not host the big one:** use a smaller open model (see `LOCAL-MODELS-101.md`) for the 80% of tasks that do not need it.

## 5. Cost comparison worksheet (fill in with current, dated quotes; the blanks are deliberate)

Define the workload first, from your own logs or a realistic estimate.

| Workload input | Value |
|---|---|
| Requests per day (peak, average) | ____ / ____ |
| Average input tokens per request | ____ |
| Average output tokens per request (include reasoning tokens) | ____ |
| Share of input that is a cacheable prefix | ____ % |
| Required latency (time to first token, tokens/s) | ____ |
| Required availability and regions | ____ |
| Retention / residency requirements | ____ |

Managed API:
```
monthly = (input_tokens_per_month / 1e6) * input_price_per_M
        + (cached_input_tokens_per_month / 1e6) * cached_price_per_M
        + (output_tokens_per_month / 1e6) * output_price_per_M
        + egress + commitments + support plan
prices quoted on ____ (date) from ____ (source), region ____
```

Self-hosted:
```
monthly = GPU_count * (hourly_rental or amortised_capex_per_hour) * hours_in_month
        + power and cooling (on-prem) + networking + storage for weights and logs
        + (engineers_FTE_fraction * loaded_cost) + redundancy (standby nodes) 
        + upgrades/testing environment
effective cost per M tokens = monthly / (measured_sustained_tokens_per_month / 1e6)
```
- Use **measured sustained throughput at your concurrency and context lengths**, from your own load test, not a vendor
  peak. Apply the five questions in `LOCAL-MODELS-101.md` section 9.
- Utilisation is the swing factor: a node that is busy 20% of the day costs five times as much per token as one busy 100%.
- Quality-adjusted cost: cost per *accepted* task, not per token. If model A needs two retries and model B none, compare per success.
- Include the cheaper alternative: the same task on a smaller model, or routing easy requests to a small model.
- Re-run the sheet with a 3x and a 0.3x traffic scenario.

## 6. Evaluation plan on your own tasks

1. **Golden set**: 50-200 real tasks from your work (sanitised), each with a checkable outcome (tests pass, schema valid,
   rubric score by two reviewers). Freeze it; version it; keep a held-out part you never tune against.
2. **Baselines**: your current model/vendor, a small open model, and the candidate. Same prompts, same tools, same sampling.
   Run each several times; report spread, not one run.
3. **Tool and agent behaviour**: multi-step tool calls, malformed-argument recovery, long-context retrieval, instruction
   hierarchy. Do not substitute public benchmark scores; vendor-reported benchmarks may include vendor-internal suites.
4. **Red team**: prompt injection through tool outputs and documents, data exfiltration attempts, jailbreaks relevant to the
   acceptable-use policy, secrets in context, over-eager destructive actions in agent loops. Test with the exact
   serving configuration and system prompts you will ship.
5. **Regression**: on every change (model revision, quantization, engine version, driver, chat template, system prompt)
   rerun the golden set; fail the rollout if the pass rate drops beyond a threshold you set in advance.
6. **Operational tests**: cold start time, behaviour at 2x peak, failure of one GPU/node, long prompts, token-cap truncation
   rate, p95/p99 latency.
7. **Report**: hardware, engine and version, model revision hash, quantization, context, concurrency, sampling, date.

## 7. Governance

- **Pin everything:** model repo revision (commit sha), file hashes, tokenizer/chat-template files, engine version, driver, container
  image digest. "main" is not a version.
- **Hash on download; keep the licence text** next to the weights. Mirror to internal storage; deploy only from the mirror.
- **Change control:** model or engine upgrades go through the regression suite; keep the previous version deployable.
- **Logging:** log prompts/outputs only under a stated retention and access policy; decide what is redacted; log model revision
  with every request so incidents can be traced.
- **Who may fine-tune:** a named owner approves data sources, licence review, and release of any derived weights; fine-tuned weights
  are inventory (own hash, own eval, own licence note) and are not to be uploaded or shared without sign-off.
- **Acceptable use:** map the vendor's AUP to your internal policy; assign who monitors compliance.
- **Access:** least privilege for the inference endpoint; separate keys per application; rate limits.
- **Exit plan:** how to switch model or vendor in a week (abstraction layer, prompt portability tests).

## 8. What we would test first (in order, cheapest first)

1. Read the licence and the model card in full; list every restriction that touches your use case. Stop here if any is a blocker.
2. Check the file list: which precisions are released, total size, and whether the engine versions the card names run on your GPUs.
3. Try the **managed endpoint** with your golden set (no hardware needed). If it does not beat your baseline on your tasks, you are done.
4. Only if it wins: size self-hosting with the section 4 arithmetic and a real quote, and estimate utilisation honestly.
5. Run a short self-hosted pilot on rented multi-node GPUs for a bounded budget, measuring sustained throughput at your concurrency.
6. Red-team the pilot configuration.
7. Decide: managed, self-host, or a smaller model for most traffic with this one as an escalation tier.

## 9. [VERIFY] list for this guide
- Hugging Face model card: precision(s), repo name, file sizes, exact licence text and AUP.
- 55B active / 1.1T / 1M context: re-read the AWS page at decision time (TechCrunch did not state active parameters).
- Whether vLLM/SGLang support is in a released version or needs a branch; recipe and flags.
- KV cache layer/head shape for the sizing worksheet (not published on the pages we read).
- Revenue threshold wording for Model-as-a-Service in the licence itself.
