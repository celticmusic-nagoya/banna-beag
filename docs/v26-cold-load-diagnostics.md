# v26 cold-load diagnostics — 2026-12-05 JST

Current approved main 6aa092814a87c2aaf4dd1b3f6760b815ce59155f; exact v25 production release 15858910887 and Lighthouse 15858085926 independently downloaded. ZIP SHA-256 8b9108158804fd644040eeef107f0475df34cccdeb86c213eac4b2854f496ee7 and 57a1068278edf5f84d5d38680f3c537619472478f250c1f7eaa6633b8138818b; CRC and release 94/94 checksums pass. Lighthouse checksum-list binding 9068badff845014fe4a43344fb2379c690031f0004041479779c34e28d919656 matches actual release. No source edits or deployment.
 
| Sample | Performance | TBT ms | LCP ms | Benchmark index | Main thread ms | Style/layout ms | Script eval ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 73 | 958.5 | 3002.4 | 1712.5 | 1888.5 | 657.0 | 41.3 |
| 2 | 93 | 81 | 3152.1 | 2402.5 | 596.0 | 256.6 | See original report |
| 3 | 93 | 80 | 3152.3 | 2453.5 | 618.6 | 251.9 | 39.9 |

All transfer 513726 bytes; no third-party requests in summary; same LCP village portrait poster, preload and high priority already present. Slow sample benchmark index about 29% below fast median, and long tasks 384ms unattributed / 341, 242, 168, 109ms document attributed. Script evaluation alone does not account for slow sample. Document attribution is not proof of JavaScript causation. Mainthread Other 1015ms vs ~236–258ms. LCP is actually lower in low-score sample, so investigate TBT separately from LCP. Raw traces were not retained in original production report. 
New diagnostic-only PR: keep v25 release and existing QA/publication gates unchanged; capture raw traces of official PR audits, then 2 alternating pairs of exact v25 vs isolated copy with seven executable script tags removed. JSON-LD and inert event JSON retained, assets/CSS unchanged. Control intentionally nonfunctional and never eligible for release. Record environment benchmark, LCP phase, long tasks and inclusive renderer event durations (not additive); preserve raw trace data. Actual device/field QA not conducted. Do not remove scripts, change publication thresholds, or adopt any speed optimization solely from this diagnostic. Further changes require evidence-backed candidate and explicit approval.
