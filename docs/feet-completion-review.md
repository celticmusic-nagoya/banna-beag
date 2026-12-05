# Fiddle / bodhran lower-body completion — work record

Director approved the earlier visual correction and requested main merge on 2026-12-05 JST. Scope: complete both musicians' feet, preserve the original layered illustration, interactions and animations. This approval is not a waiver of release QA.

## Verified baseline
Main 6aa092814a87c2aaf4dd1b3f6760b815ce59155f (v25), production QA 47366876742, release artifact 15858910887. Actual ZIP SHA-256 8b9108158804fd644040eeef107f0475df34cccdeb86c213eac4b2854f496ee7; CRC and 94/94 file checksums pass. The current separate v26 diagnostics PR #40 is unrelated and must not be merged as a substitute.

| Asset | Size | Frames | SHA-256 |
| --- | --- | --- | --- |
| village-still-fiddle.webp | 256x320 | 1 | bc8cc0b34d4aee031b44b00ad01d4efcc7347a09465916d1ebc746e0c3b4333b |
| village-character-fiddle.webp | 256x320 | 6 | 5e6cf01391e531a6943f5a61811a07ff4ebd41d101c80812c5430be76763d98a |
| village-still-bodhran.webp | 199x320 | 1 | 2d6c1d1dc98c3f56ca17544aec038dd71dcd791c3b3017e082fc84f674d7c8b5 |
| village-character-bodhran.webp | 199x320 | 6 | 9decbb72507a92cc90f379971330c118124aa0d1c7cd6690b229355f9f3e0df0 |

Both animation frame durations [180,150,180,180,150,180] ms. Pixel inspection confirms missing lower legs/boots in original artwork, not CSS clipping. Fiddle alpha touches bottom in all six frames; bodhran hem reaches bottom or one pixel above in all six. Mobile poster visibly lacks feet, while desktop foreground composition naturally occludes the lower bodies. Both poster and live layers require alignment; do not replace the whole scene with the generated screenshot.

## Local reconstruction trial: REJECTED
Exact approved visual reference (841x1870 PNG, 2476264 bytes): SHA-256 ba28856e5448a5a8494f971f1465f25f605284a169676de04faa4737e5df1b3a. Contains phone status bar, background and neighboring characters, so do not publish/register the entire screenshot. Retain source in existing conversation/library. Local extraction of lower-leg polygons and alpha-composite behind original stills actually executed. Reproduction script scripts/feet_completion_trial.py. Output PNG SHA-256:
- bb-feet-fiddle-trial.png: 1a79c2349283556dc130823534380b574d6d783a40446f22d2bb9b60c2ee0e91 (142378 bytes)
- bb-feet-bodhran-trial.png: 77486744294a3060067ba997b7c542ae2cea7c7300e92ffa3c9cbd8abe5ccad4 (135869 bytes)

Visual inspection FAIL: fiddle knees/leg width seam unnatural, chair pixels remain and the right boot in source is occluded by dancer's hand (trial duplicates left leg); bodhran boot masks retain paving pixels. Trial is not deployable and no binary is registered in public repo. No changes to main, workflows, original assets or current public site. No merge.

## Next actual work and acceptance
Obtain clean independent transparent lower-leg art in the approved style with both feet complete, no surrounding pixels; preserve top-half pixels. Confirm static and all six motion frame placements with original timings, exact upper-body scale, stool/ground contact and occlusion. Update mobile static poster and live layer together, inspect desktop natural occlusion rather than bringing feet in front of tables. Verify 15 widths, animation, interaction, no crop or transparent halo, and all untouched release asset hashes; compare actual screenshots before invoking existing merge/publication gates. Existing authorization is recorded for the scoped correction; no unrelated visual changes. No native device QA or candidate browser test executed yet.


## R04 website candidate — 2026-12-06 JST
R04 Library ZIP fe1be748e1727df836212e99285cdf19080c893e05af9c6471cc14e5351d09e1 and exact v25 main release 8b9108158804fd644040eeef107f0475df34cccdeb86c213eac4b2854f496ee7 reverified. Binary transfer initially exceeded tool call limit; increased range size and verified standalone animation Git blob d94b60b6322faf083cd7750b213ba3b38f5449c3, then all five R04 input assets packaged in assets/banna-feet-r04-inputs.zip, 1320778 bytes SHA-256 946a09e8d5c2be08133049b8323ebfac37abf004668e2ad177861cbbc24cc81d, Git blob c697222e7d4016d80d29171b597f6dadb779e7aa (exact local match). No external source, no whole generated screenshot uploaded.
Local review build of scripts/review_r04_feet.py succeeded against verified v25: 93 baseline nonmanifest files protected except HTML and CSS; original 87 WebPs unchanged, seven versioned WebPs generated, 101 release checksums expected. All six motion frames decoded with original 180/150/180/180/150/180ms durations and fixed region zero changes. Exact prior CSS contained size and anchor used, extended lower body only. Shadow added to a copy of portrait shadow. Static posters updated by local difference mask from reconstructed original vs new composition to avoid repainting unrelated figures; lossy poster recompression may affect pixels outside patch. Actual local portrait/desktop poster inspected: mobile completed boots, desktop feet naturally obscured by foreground table/people. Local poster sizes 169606 and 503220 bytes within prior budgets. Local Chromium navigation was ERR_BLOCKED_BY_ADMINISTRATOR. Browser QA and exact remote generated candidate not yet verified; new QA preserves old regression checks, adjusts poster URLs, checks actual motion URL, dimension and geometry, screenshots and frame audit of new assets. Prior visual grounding remains approximate and must be verified on actual screenshots. This draft is review-only despite existing scoped approval; no main/publish until full QA and exact adoption pin. PR #40 independent.
