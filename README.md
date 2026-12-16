# WorkEscrowJudge — AI-judged freelance escrow verdicts on GenLayer

An Intelligent Contract that judges freelance work the way a human reviewer
would — by reading the brief, the acceptance criteria, and the proof of
work — and records a consensus verdict on-chain.

## Why

Escrow and marketplace contracts can verify hashes, signatures, and token
transfers, but they cannot answer the question that actually releases
payment: *"Did the freelancer do what was asked?"* That judgment is
subjective, which is exactly what GenLayer validators are for.

## How it works

1. **Client** calls `create_job(title, brief, criteria)` — plain language,
   no formal spec needed.
2. **Freelancer** calls `submit_proof(job_id, proof_text, proof_url)` with a
   description and/or a public link (repo, article, demo page…).
3. **Anyone** calls `judge(job_id)`. Validators fetch the proof page,
   prompt an LLM to score the work 0–100 against the criteria, and reach
   subjective consensus via the **prompt-comparative equivalence
   principle** (verdicts must agree on pass/fail, scores within 15 points).
4. The verdict (`score`, `passed`, `reason`) is stored on-chain and readable
   via `get_verdict(job_id)` / `get_job(job_id)` — an attestation any
   escrow, marketplace, or reputation system can act on.

The contract deliberately holds no funds: it is the judging layer, safe to
deploy and demo on Studio/testnet, and composable with a separate escrow
that releases payment when `passed == true`.

## Contract

`contracts/work_escrow_judge.py` — one `gl.Contract`, `TreeMap[u256, str]`
job registry (JSON records), defensive LLM-output parsing (dict or fenced
JSON, score clamping), strict judging prompt (vague claims score low).

## Try it

Deploy in [GenLayer Studio](https://studio.genlayer.com) (paste the
contract, deploy on Studio Next), or with the CLI:

```bash
npm install -g genlayer
genlayer deploy --contract contracts/work_escrow_judge.py
```

Example flow:

```
create_job("Landing page copy",
           "Write hero copy for a coffee subscription landing page",
           "Headline under 8 words; mentions freshness; clear call to action")
submit_proof(0, "Headline: 'Fresh beans, roasted weekly.' CTA: 'Start your subscription'", "")
judge(0)
get_verdict(0)  -> {"status": "judged", "score": ..., "passed": ..., "reason": "..."}
```

## Tests

```bash
python3 tests/test_parse_verdict.py
```

Covers the pure verdict parser locally (plain JSON, code-fenced JSON, dict
input, score clamping, garbage input). Full judging runs on GenVM
validators, so it is exercised by deploying to Studio.

## Roadmap

- Optional GEN escrow variant: payable `fund_job` + release/refund on verdict
- Multi-round revision: freelancer resubmits after a failed verdict with the
  judge's reason as feedback
- Reputation view: per-freelancer pass rate across judged jobs

## License

MIT
