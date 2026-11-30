#!/usr/bin/env python3
"""Atomic production ledger: checkpoints, dependency invalidation and safe retries."""
import argparse
import contextlib
import fcntl
import hashlib
import json
from pathlib import Path
import time

ACTIVE = {"submitting", "submission_unknown", "queued", "running"}
TRANSITIONS = {
    "submitting": {"submission_unknown", "queued", "running", "succeeded", "failed"},
    "submission_unknown": {"queued", "running", "succeeded", "failed"},
    "queued": {"running", "succeeded", "failed"},
    "running": {"succeeded", "failed"},
}


def fingerprint(spec, root):
    value = {k: v for k, v in spec.items() if k not in ("id", "max_attempts")}
    inputs = {}
    for name in spec.get("inputs", []):
        path = root / name
        if not path.is_file():
            raise ValueError("Missing input: " + name)
        h = hashlib.sha256()
        with path.open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                h.update(block)
        inputs[name] = h.hexdigest()
    return hashlib.sha256(json.dumps({"spec": value, "inputs": inputs}, sort_keys=True).encode()).hexdigest()


class Ledger:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.root = self.path.parent

    @contextlib.contextmanager
    def transaction(self):
        self.root.mkdir(parents=True, exist_ok=True)
        with self.path.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            state = json.loads(self.path.read_text()) if self.path.exists() else {"version": 1, "jobs": {}, "events": []}
            yield state
            temp = self.path.with_suffix(".tmp")
            temp.write_text(json.dumps(state, ensure_ascii=False, indent=2)+"\n")
            temp.replace(self.path)

    def configure(self, specs):
        by_id = {s["id"]: s for s in specs}
        if len(by_id) != len(specs):
            raise ValueError("Duplicate job IDs")
        visited, visiting = set(), set()
        def visit(jid):
            if jid in visiting:
                raise ValueError("Dependency cycle")
            if jid not in by_id:
                raise ValueError("Unknown dependency: " + jid)
            if jid in visited:
                return
            visiting.add(jid)
            for dep in by_id[jid].get("depends_on", []):
                visit(dep)
            visiting.remove(jid)
            visited.add(jid)
        for jid in by_id:
            visit(jid)
        signatures = {jid: fingerprint(spec, self.root) for jid, spec in by_id.items()}
        with self.transaction() as state:
            changed = {jid for jid in by_id if jid in state["jobs"] and state["jobs"][jid]["signature"] != signatures[jid]}
            removed = set(state["jobs"]) - set(by_id)
            if any(state["jobs"][jid]["status"] in ACTIVE for jid in changed | removed):
                raise ValueError("Resolve in-flight/unknown jobs before changing their input specification")
            affected = set(changed)
            while True:
                more = {jid for jid, spec in by_id.items() if set(spec.get("depends_on", [])) & affected}
                if more <= affected:
                    break
                affected |= more
            if any(state["jobs"][jid]["status"] in ACTIVE for jid in affected if jid in state["jobs"]):
                raise ValueError("Resolve active downstream tasks before invalidating")
            for jid, spec in by_id.items():
                existing = state["jobs"].get(jid)
                if existing is None or jid in affected or existing.get("status") == "retired":
                    history = existing.get("history", []) + [existing] if existing else []
                    state["jobs"][jid] = {"spec": spec, "signature": signatures[jid],
                        "status": "pending", "attempts": existing.get("attempts", 0) if existing else 0,
                        "task_id": None, "output_sha256": None,
                        "history": history}
            for jid in removed:
                state["jobs"][jid]["status"] = "retired"
            state["events"].append({"time": time.time(), "event": "configure", "invalidated": sorted(affected)})
        return sorted(affected)

    def begin(self, jid):
        with self.transaction() as state:
            job = state["jobs"][jid]
            if fingerprint(job["spec"], self.root) != job["signature"]:
                raise ValueError("Inputs changed; configure the ledger to invalidate this job and its dependents")
            if job["status"] in ACTIVE:
                raise ValueError("Task already submitted or outcome unknown; query/reconcile instead of resubmitting")
            if job["status"] == "succeeded":
                output = self.root / job["spec"]["output"]
                actual = hashlib.sha256(output.read_bytes()).hexdigest() if output.is_file() else None
                if actual == job["output_sha256"]:
                    return {"action": "reuse", "job": job}
                raise ValueError("Output changed or missing; explicitly invalidate before regeneration")
            if job["status"] not in ("pending", "failed"):
                raise ValueError("Job is not runnable")
            for dep in job["spec"].get("depends_on", []):
                upstream = state["jobs"][dep]
                if upstream["status"] != "succeeded":
                    raise ValueError("Dependency is not complete: " + dep)
                output = self.root / upstream["spec"]["output"]
                actual = hashlib.sha256(output.read_bytes()).hexdigest() if output.is_file() else None
                if actual != upstream["output_sha256"] or fingerprint(upstream["spec"], self.root) != upstream["signature"]:
                    raise ValueError("Dependency inputs/output changed: " + dep)
            if "max_attempts" in job["spec"] and job["attempts"] >= job["spec"]["max_attempts"]:
                raise ValueError("Generation budget exhausted")
            job.update(status="submitting", attempts=job["attempts"]+1, task_id=None, reason=None, output_sha256=None)
            state["events"].append({"time": time.time(), "event": "begin", "id": jid})
            return {"action": "submit", "signature": job["signature"], "attempt": job["attempts"]}

    def update(self, jid, status, task_id=None, reason=None):
        with self.transaction() as state:
            job = state["jobs"][jid]
            if status not in TRANSITIONS.get(job["status"], set()):
                raise ValueError("Invalid state transition: " + job["status"] + " → " + status)
            if status in ("queued", "running") and not (task_id or job["task_id"]):
                raise ValueError("Persist provider task ID before polling")
            if status == "failed" and not reason:
                raise ValueError("Failure requires confirmed reason; timeout alone is submission_unknown")
            if status == "succeeded":
                output = self.root / job["spec"]["output"]
                if not output.is_file() or output.stat().st_size == 0:
                    raise ValueError("Successful job needs a real nonempty output")
                job["output_sha256"] = hashlib.sha256(output.read_bytes()).hexdigest()
            job.update(status=status, task_id=task_id or job["task_id"], reason=reason)
            state["events"].append({"time": time.time(), "event": status, "id": jid, "task_id": job["task_id"], "reason": reason})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("configure"); p.add_argument("specs", type=Path)
    p = sub.add_parser("begin"); p.add_argument("id")
    p = sub.add_parser("update"); p.add_argument("id"); p.add_argument("status"); p.add_argument("--task-id"); p.add_argument("--reason")
    sub.add_parser("status")
    args = parser.parse_args(); ledger = Ledger(args.ledger)
    if args.command == "configure":
        result = {"invalidated": ledger.configure(json.loads(args.specs.read_text()))}
    elif args.command == "begin":
        result = ledger.begin(args.id)
    elif args.command == "update":
        ledger.update(args.id, args.status, args.task_id, args.reason); result = {"recorded": True}
    else:
        result = json.loads(args.ledger.read_text())
    print(json.dumps(result, ensure_ascii=False))
