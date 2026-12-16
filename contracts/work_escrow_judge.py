# v0.1.0
# { "Depends": "py-genlayer:test" }
"""WorkEscrowJudge — freelance escrow judged by GenLayer validators.

A client opens a job with a plain-language brief and acceptance criteria.
A freelancer submits proof of work (text and/or a public URL). Anyone can
then trigger judging: validators fetch the proof page (if a URL was given),
ask an LLM to score the work against the criteria, and reach subjective
consensus with the prompt-comparative equivalence principle. The verdict
(score 0-100, pass/fail, short reason) is stored on-chain.

This is a judging/attestation contract: it records the verdict that an
escrow, marketplace, or reputation system can act on. It deliberately
holds no funds, so it is safe to deploy and demo on Studio/testnet.
"""

from genlayer import *
import json


def _parse_verdict(raw) -> dict:
    """Parse an LLM verdict defensively (dict or JSON string)."""
    if isinstance(raw, dict):
        data = raw
    else:
        text = str(raw).replace("```json", "").replace("```", "").strip()
        start, end = text.find("{"), text.rfind("}")
        data = json.loads(text[start : end + 1]) if start >= 0 else {}
    score = int(data.get("score", 0))
    score = max(0, min(100, score))
    return {
        "score": score,
        "passed": bool(data.get("passed", score >= 70)),
        "reason": str(data.get("reason", ""))[:500],
    }


class WorkEscrowJudge(gl.Contract):
    owner: str
    job_count: u256
    jobs: TreeMap[u256, str]  # job_id -> JSON record

    def __init__(self):
        self.owner = str(gl.message.sender_address)
        self.job_count = u256(0)

    # ── write ────────────────────────────────────────────────────────────
    @gl.public.write
    def create_job(self, title: str, brief: str, criteria: str) -> u256:
        """Open a job. Returns the new job id."""
        job_id = self.job_count
        self.jobs[job_id] = json.dumps(
            {
                "client": str(gl.message.sender_address),
                "title": title[:200],
                "brief": brief[:2000],
                "criteria": criteria[:2000],
                "freelancer": "",
                "proof_text": "",
                "proof_url": "",
                "status": "open",  # open -> submitted -> judged
                "score": -1,
                "passed": False,
                "reason": "",
            }
        )
        self.job_count = u256(int(self.job_count) + 1)
        return job_id

    @gl.public.write
    def submit_proof(self, job_id: u256, proof_text: str, proof_url: str) -> None:
        """Freelancer submits proof of work for an open job."""
        job = json.loads(self.jobs[job_id])
        if job["status"] != "open":
            raise Exception("job is not open")
        job["freelancer"] = str(gl.message.sender_address)
        job["proof_text"] = proof_text[:4000]
        job["proof_url"] = proof_url[:500]
        job["status"] = "submitted"
        self.jobs[job_id] = json.dumps(job)

    @gl.public.write
    def judge(self, job_id: u256) -> None:
        """Validators score the submitted proof against the criteria."""
        job = json.loads(self.jobs[job_id])
        if job["status"] != "submitted":
            raise Exception("job has no submission to judge")

        brief, criteria = job["brief"], job["criteria"]
        proof_text, proof_url = job["proof_text"], job["proof_url"]

        def nondet() -> str:
            evidence = proof_text
            if proof_url.startswith("http"):
                try:
                    page = gl.nondet.web.get_text(proof_url)
                    evidence = (evidence + "\n\nPAGE CONTENT:\n" + str(page)[:6000]).strip()
                except Exception:
                    evidence = (evidence + "\n\n(proof page could not be fetched)").strip()
            prompt = f"""You are an impartial judge for a freelance work escrow.

JOB BRIEF:
{brief}

ACCEPTANCE CRITERIA:
{criteria}

FREELANCER'S PROOF OF WORK:
{evidence[:8000]}

Score how well the proof satisfies the acceptance criteria, 0-100.
passed is true only if score >= 70 and every criterion is substantially met.
Be strict: vague claims without concrete evidence score low.
Respond with ONLY this JSON, nothing else:
{{"score": <int 0-100>, "passed": <true|false>, "reason": "<one or two sentences>"}}"""
            raw = gl.nondet.exec_prompt(prompt)
            return json.dumps(_parse_verdict(raw), sort_keys=True)

        result = gl.eq_principle.prompt_comparative(
            nondet,
            "Both verdicts must agree on passed (true/false), and the scores "
            "must be within 15 points of each other. The reason wording may differ.",
        )
        verdict = _parse_verdict(result)
        job["score"] = verdict["score"]
        job["passed"] = verdict["passed"]
        job["reason"] = verdict["reason"]
        job["status"] = "judged"
        self.jobs[job_id] = json.dumps(job)

    # ── view ─────────────────────────────────────────────────────────────
    @gl.public.view
    def get_job(self, job_id: u256) -> str:
        return self.jobs[job_id]

    @gl.public.view
    def get_job_count(self) -> u256:
        return self.job_count

    @gl.public.view
    def get_verdict(self, job_id: u256) -> str:
        job = json.loads(self.jobs[job_id])
        return json.dumps(
            {
                "status": job["status"],
                "score": job["score"],
                "passed": job["passed"],
                "reason": job["reason"],
                "freelancer": job["freelancer"],
            }
        )
