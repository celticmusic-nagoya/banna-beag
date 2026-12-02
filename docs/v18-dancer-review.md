# v18 dancer-only release review

User cleared stout: no stout changes. Base v17 e006e8b54147674c7e1f237ec667766265b3cab2.

Verified candidate a1d4febb63a0fa7f1f7a6b5596c5df8f38af48e8 / Browser QA 46898198524 success. Original dancer 337770 bytes, six frames; candidate 413864 bytes, 18 frames, exact alpha through encoding, 1020 ms unchanged loop, quality 92. Lighthouse 94/96/96, other categories 100 each. Adjacent mean premultiplied RGBA difference 0.0470905 -> 0.0215966 (54.1% lower), maximum 0.063188 -> 0.035874 (43.2% lower), loop edge 0.025450 -> 0.009881. Diagnostics describe pixel differences, not anatomical naturalness. Synchronized comparison GIF: https://github.com/celticmusic-nagoya/banna-beag/actions/runs/46898198524/artifacts/15612767210 .

No approval record exists yet. The final candidate SHA is pinned and main generation is prohibited without explicit approved v18_adoption.json matching source, candidate and review run. The public byte check now also includes the v18 asset. Keep v17 public until approval and exact-main QA. Visual acceptance and Android playback are outstanding.
