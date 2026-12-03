# v21 editorial review

Baseline v20 2ee40bbcebfd22998825f45e3f600a7b2b104fca. Director reported low/baseline-shifted numeral in 第5回. Inherited Georgia prioritizes Latin numeral glyphs before Japanese fallback; remedy Japanese Mincho-first and fullwidth digit in the Japanese event heading, preserve English display type. Existing 1440 and 390 browser captures inspected: market card desktop has excessive unused space and mobile title breaks inside event name; consolidate desktop date/copy into a two-column layout and keep meaningful title phrases. Explicit English title parts for MEIEKI; improve market prose without changing dates, organizer links or performance facts. Gallery absent in initial desktop full-page capture due to content-visibility auto; existing scroll/decode tests and new scrolled gallery captures distinguish this from missing gallery. No asset, hero scene markup, motion or third-party changes. PR-only until director acceptance. Windows native and Android real device appearance need confirmation. Prior v20 fairy intermittent close and mobile selection highlight not addressed by this editorial-only revision.

## Regression repair

Initial QA 47033177423 failed at immediate visibility assertion after closing fairy tooltip, as in v20 main attempt 1. Candidate keeps the village section markup and art unchanged, but changes controller: explicit mouse dismissal inhibits both marker and silhouette pointerenter until genuine coordinate movement, then restores hover. Added deterministic synthetic stationary boundary events and real movement recovery check without weakening existing assertions. Cause hypothesis is hit-test changes when close button is removed; exact cause not yet independently proven. No v20 source/publication change.

## Narrow-width visual refinement

Run 47033864627: browser regression, exact v20 baseline, release checksums and Lighthouse passed. Artifact 15685640954 actual 320px capture showed lonely final 市） and 表示 fragments. Group city as an unbroken inline span, deliberately break before it at <=360px, shorten Instagram disclosure/link labels, verify narrow action lines. No additional scene or asset changes. Re-run all gates on new head before adoption.

## Director approval — 2026-12-03

ok：v21を正式採用し、main統合・公開・公開後QAを実行してください。

Approved exact head 0465707dea1adcee8a978ba0e2a62b33d243e19a, successful Browser QA 47034672228, artifact 15685962788. Rechecked downloaded ZIP digest, CRC and all 92 checksums; all 86 WebPs byte-identical to v20. Only HTML, CSS and manifest/checksum metadata differ. Lighthouse median 93, other categories 100. Exact approved 91 non-manifest files and original manifest pinned in scripts/v21_adoption.json. Main QA and public-byte verification required. Windows native and Android physical-device QA remain outstanding.
