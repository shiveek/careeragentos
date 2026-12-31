# Job Discovery & Scheduling Architecture

## Overview

Phase 14 transforms CareerAgentOS into an automated job discovery, deduplication, ranking, and eligibility evaluation platform while preserving existing evidence grounding, human checkpoint boundaries, and workstation browser runner contracts.

```text
Configured Job Sources (Ashby, Lever, Greenhouse, RSS, Generic JSON)
      ↓
Job Discovery Service (`JobDiscoveryService`)
      ↓
Normalization (`NormalizedJob`)
      ↓
Deduplication Engine (`JobDeduplicationEngine`: External ID -> Canonical URL -> Content Hash)
      ↓
JD Analysis (`JDAnalyzer` Structured Output)
      ↓
Semantic Candidate Match (`MatchEngine` 6-Factor Model)
      ↓
Deterministic Ranking (`JobRankingService`) & Eligibility (`JobEligibilityService`)
      ↓
Application Task Queue (`ApplicationTask` QUEUED)
      ↓
Local Workstation Runner Node (Playwright Browser Execution)
      ↓
Human Checkpoint when required (`WAITING_FOR_HUMAN`)
```

---

## Core Invariants & Safety Constraints

1. **Workstation Browser Runner Isolation**: Playwright browser automation remains strictly local to the user's PC.
2. **Zero Qualification Fabrication**: Tailoring is strictly restricted to facts in candidate knowledge base (`CandidateProfile`, `CandidateSkill`, `CandidateProject`, `CandidateEvidence`).
3. **No Credential Storage**: Zero external job-site passwords stored.
4. **Human Checkpoints**: Automatically halts at CAPTCHAs, MFA, or unconfirmed questions (`WAITING_FOR_HUMAN` -> `NEEDS_ACTION`).
