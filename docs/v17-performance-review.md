# v17 delivery-only review

Base main 3931e0b1b266fe3ba0219b8664d3c39b831f7cb7; v16 release 46834373732. Source artifacts: 15580633831 (Lighthouse) and 15581617043 (release).

Baseline: mobile 80/93/93, median 93; LCP 3152/3154/3154 ms; TBT 523/0/0 ms. Representative LCP render delay 2400 ms (76%). Python HTTP server has no compression; keep measurement method identical for comparability. No new binaries, art edits, target/gate changes or dependency additions.

Candidate: responsive preload before inline CSS; low fetch priority on lazy/decorative images; defer ambient motion until poster decode and two animation frames + 400 ms. Character interaction remains independent. Test same 15 widths, six fairy routes, reduced motion and visibility; verify one matching poster fetch, post-decode ambient readiness and hashes. Compare exact candidate Lighthouse three cold runs against baseline, plus asset bytes and visual evidence. 95 is a target, existing release gate is 90. Do not claim improvement until evidence exists; no main merge/publication without director approval.
