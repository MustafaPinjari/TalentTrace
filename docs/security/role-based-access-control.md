# Role-Based Access Control (RBAC)

> **Status:** Primary role choices (`student`, `placement_officer`, `recruiter`, `institution_admin`) **Implemented** on `accounts.User`; fine-grained DRF permission classes and tenant membership policies are **Planned**.

## Role Matrix

| Capability | Student | Placement Officer | Recruiter | Institution Admin |
|---|---|---|---|---|
| Manage own evidence & profile | Yes | Read (tenant) | Consented only | Audit / policy |
| View own skill-gap & learning path | Yes | Read (tenant) | No | Read (tenant) |
| Run practical assessments | Yes | Trigger / review | View verified score | Policy config |
| Generate AI advisory shortlists | No | Trigger / inspect | No | Audit |
| **Approve final drive eligibility** | **No** | **Yes (Mandatory)** | **No** | **Audit / Override** |
| View recruiter drive cohorts | No | Yes | Approved only | Yes |
| Manage tenant users & audit logs | No | Partial | No | Yes |
