# v25 performance experiment (not a release candidate)

Baseline main 613fcf2ff9b7c8b886f3c23e420c92e189d948a0, v24 production QA 47326554646, artifact 15837586468. Downloaded actual release ZIP and Lighthouse artifact 15837254144; CRC and 93/93 checksums passed; Lighthouse samples tied to checksum list SHA-256 726de66f9d114ce75abca78397e9bc9c27022647e76735a410900cc2d6d935ee.

Observed three cold audits:
- Performance 88/93/92, LCP 3078/3154/3229 ms, TBT 258/77/84 ms, CLS 0/0/0.
- LCP is the village portrait poster. Render delay 2225/2702/2437 ms (72/86/75%), load time 36/0/88 ms in the Lighthouse simulated breakdown. Style/layout work 605/268/261 ms. HTML 176125 bytes, CSS 63283 bytes, mobile initial transfer ~546 KiB; unused CSS estimate ~29 KiB (single viewport, not proof of globally dead CSS).
- Hypothesis: defer below-fold style/layout with CSS content-visibility and estimated intrinsic sizes. Existing gallery already uses content-visibility. Do not remove historical CSS or change artwork without cross-state coverage.
- Isolated experiment copy only; main release remains exact v24. Three alternating paired cold measurements on one runner; compare medians and raw samples, layout geometry and screenshots at 320/390/1024/1440, tooltip smoke, overflow, CLS and accessibility. Estimated placeholder sizes are experimental, not asserted exact. No experiment publication, no new image, no external account, no source deletion. If results are neutral or worse, discard experiment as release option, retain evidence and investigate another bottleneck. Eligibility is not approval; full regression and explicit adoption needed before any changed release. No physical device or field metric claim.
