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
