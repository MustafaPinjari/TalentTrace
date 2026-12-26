# Data Provenance & Integrity Architecture

**Applies To:** `services/core-api` (`evidence`, `competencies`, `audit`, `placements`)

---

## 1. End-to-End Evidence Provenance Chain

Every student competency claim and placement eligibility approval traces back to cryptographically fingerprinted evidence and immutable audit events:

```mermaid
flowchart LR
    Sub["Student Submission (URL / Validated Attachment)"] --> Hash["SHA-256 Artifact Fingerprint"]
    Hash --> CompClaim["SkillCompetency (state = claimed)"]
    CompClaim --> Agent["Agent 1 + 2 Advisory Scan (state = ai_inferred)"]
    Agent --> Hist1["CompetencyHistory (evidence_ids[])"]
    Agent --> Officer["T&P Officer Review (Verified / Flagged / Rejected)"]
    Officer --> Hist2["CompetencyHistory (state = verified, actor = officer)"]
    Officer --> Audit["AuditEvent (sequence_number + prev_event_hash -> event_hash)"]
```

## 2. Provenance Guarantees

- **Immutable Artifact Fingerprints (`evidence.EvidenceArtifact`):** `sha256_fingerprint` hashes `institution_id`, `user_id`, `kind`, `title`, `source_url`, `summary`, `original_filename`, and `file_size_bytes` on save.
- **File Attachment Safety:** Uploads allow only `.pdf`, `.png`, `.jpg`, `.jpeg`, `.md`, `.txt`, `.zip` under 5 MB; scripts/HTML/executables are rejected.
- **Three-Tier Competency Provenance (`competencies.SkillCompetency` & `CompetencyHistory`):** `claimed_level` (student-declared), `ai_inferred_level` + `ai_confidence_score` (advisory), and `verified_level` + `verified_by` (human officer-approved) remain separate fields, with every state change appended to `CompetencyHistory.evidence_ids`.
- **Tamper-Evident Audit Ledger (`audit.AuditEvent`):** Per-institution monotonic `sequence_number` chained via SHA-256 (`AuditEvent.verify_chain()`), guarded against ORM mutations and backed by PostgreSQL append-only triggers (`audit/postgres_triggers.sql`).
