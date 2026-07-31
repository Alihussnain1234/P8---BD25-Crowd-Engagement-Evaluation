# Risk Register

Version: 1.0  
Date: 2026-07-30  
Scale: Likelihood and impact use Low, Medium or High. Residual risk assumes listed mitigations are implemented.

| ID | Risk | Likelihood | Impact | Priority | Mitigation | Owner | Related Requirements |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RR-001 | Missing CW1, CW2 and P8 source material causes scope mismatch. | High | High | Must | Keep requirements traceable to available evidence, mark open assumptions, update docs when briefs arrive. | Student developer | OBJ-010, ASM-001 |
| RR-002 | Daily, weekly, monthly and day-of-week aggregates are mixed, producing misleading analytics. | Medium | High | Must | Enforce interval selection in API, return separated series or validation errors, test mixed-interval requests. | Student developer | FR-006, FR-015, FR-016, FR-019, FR-020 |
| RR-003 | Event comparisons are interpreted as proof of causation. | Medium | High | Must | Add visible non-causation disclaimer to UI and exports; avoid causal language in labels and reports. | Student developer | FR-021, FR-022, RER-003 |
| RR-004 | Raw source row traceability is lost during import or export. | Medium | High | Must | Store import batch and source row number for every row; include traceable IDs in exports. | Student developer | FR-003, FR-004, FR-012, FR-025, FR-029 |
| RR-005 | Interface hides controls but API still permits unauthorised actions. | Medium | High | Must | Enforce server-side role checks and cover them with API authorization tests. | Student developer | FR-013, FR-027, FR-028, NFR-002 |
| RR-006 | Dataset anomalies are rejected incorrectly or accepted without visibility. | Medium | Medium | Must | Distinguish errors from warnings; accept blank event names when appropriate; preserve weekday category labels. | Student developer | FR-007, FR-008, FR-009, FR-010, FR-011 |
| RR-007 | Uploaded files introduce unsafe path or file-handling behaviour. | Low | High | Must | Restrict file type and size, strip client paths, use server-generated storage names. | Student developer | FR-001, NFR-003 |
| RR-008 | Exports omit filters or source metadata, making results hard to verify. | Medium | Medium | Should | Include filters, interval, source batch, generation time and disclaimer where applicable. | Student developer | FR-025, FR-026, RER-001 to RER-004 |
| RR-009 | Audit logs are incomplete or mutable, reducing accountability. | Medium | Medium | Must | Record required action types and make audit append-only through normal application routes. | Student developer | FR-029, NFR-012, AAR-001 to AAR-006 |
| RR-010 | Dashboard is difficult to use for keyboard or assistive-technology users. | Medium | Medium | Must | Use semantic HTML, labelled controls, keyboard tests and chart data alternatives. | Student developer | NFR-008, NFR-009, NFR-010, AR-001 to AR-006 |
| RR-011 | Optional machine-learning work consumes time or creates unsupported claims. | Medium | Medium | Could | Defer ML until MVP is complete; label models experimental and include error metrics. | Student developer | FR-033 |
| RR-012 | Local demonstration fails because Docker, PostgreSQL or environment tools are unavailable. | Medium | High | Must | Provide SQLite fallback and documented clean local setup; verify commands before submission. | Student developer | NFR-001, NFR-018 |
| RR-013 | Testing evidence is too weak for CW2 traceability. | Medium | High | Should | Maintain traceability matrix and define planned API, component, E2E, accessibility and performance tests. | Student developer | NFR-013, NFR-014, NFR-015, NFR-017 |

## Open Risk Review Items

- Confirm whether P8 imposes additional constraints that create new Must requirements.
- Confirm whether the NDA restricts storing raw coursework material or generated reports in the repository.
- Confirm whether assessment marking expects UML, wireframes or formal requirement numbering beyond this document set.

