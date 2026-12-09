# BB-SEO-01 — review only (2026-12-09 JST)

Baseline main 607cda4cd32750750c46f313dabe07647a77089f; published R26, QA 47797940464 (success), deployment and public byte checks 47798687743 (success). Release artifact 16049802590; Lighthouse 16049417295. No change to main, Pages, existing owner PRs or pinned approval/publish gates.

## Reused and reverified evidence
- Real release ZIP CRC PASS; 106/106 listed SHA-256 PASS.
- Base checksum list 57ab69d17297d54038bb75ccd2616c682f4d08849a1c5855c8a914fe0948e82c; index 4e4d4e473526d1066c7515d9c3a2088935417ffb20cf8488471ffea43863592c.
- Lighthouse linked to base checksum list: performance 91/92/92, accessibility 95/95/95, best practices and SEO 100/100/100. Representative LCP 3228.0809 ms; TBT 0 ms. These are baseline lab results, not candidate scores.
- Generated release (not raw main index) has canonical, sitemap, OGP JPEG, X card, Organization and 3 Event records, JST event lifecycle, web/SNS first and LINE optional. No GA/GTM or HTML verification token; no dedicated privacy page. Google account ownership, actual search coverage and analytics data unverified. Project robots.txt does not control host-root robots policy.

## Reproduce isolated candidate
Download exact release-candidate ZIP from QA run above. Run:
    python3 scripts/review_bb_seo01.py baseline.zip review-seo
Output directory must not exist. No production source is modified. Candidate index SHA-256 028968190052e7d20342fd8a191810e83b190427988a0d12c2cb3d0c1267489c; checksum list 51740260e45f1c6d5b0468a4a77462a6d11c4baf3dff247b0071e943bd2955e4. Only index and checksum list changed; 105 other listed files (100 image files) byte-identical. Approved manifest intentionally unchanged and candidate fails release pin: do not publish. No asset replacement.
Local HTML parse comparison passed: script/style/img/picture/button/a/link/h1/h2/h3/time elements byte-equivalent after parsing, JSON-LD equal, title and og:title consistent, no analytics tag. Candidate text changes title, description, Japanese hero lead and session intro; English headings unchanged. Real browser smoke attempted via localhost and file URL; both failed ERR_BLOCKED_BY_ADMINISTRATOR. Candidate browser/visual/Lighthouse QA NOT passed; use existing Actions runner on isolated copy, test widths 320/390/768/1024/1440 and existing 15-width suite, event lifecycle JST boundaries, hover/tap, all links, screenshots, three cold audits and unchanged asset hashes. Existing baseline CI does not qualify candidate.

## Google account boundary
Use Google Search Console URL-prefix https://celticmusic-nagoya.github.io/banna-beag/ (not shared github.io domain). Check existing property and URL Inspection before creating anything. If absent, obtain owner-issued HTML meta verification value; add via reviewed build delta and keep it persistent in future releases. Verify actual site and submit sitemap.xml; request indexing only after successful ownership verification. Official guide https://support.google.com/webmasters/answer/9008080?hl=ja
Check existing GA4 property/web stream for exact site. Obtain actual G- measurement ID from owner; do not invent one. Google tag guide https://support.google.com/analytics/answer/15756615
No new external account connection, analytics collection, tag installation, submission, publication or additional spend authorized by this review. Browser/account access not available; owner authentication required. No password or private token requested. Measurement ID is a public tag identifier, not account credentials.

## Analytics design (proposed, not active)
Prefer direct GA4 tag over GTM for minimal scope. Proposed opt-in before loading external analytics; allow withdrawal and no analytics requests before permission. Disable ads personalization and Google signals; review enhanced measurement for duplication and URL query capture; no User-ID, personal information, LINE identities, full external invitation URLs, or free-text inputs. Explicit events: view_join/view_session (once per page after section visible), view_event (fixed event ID), social_click (allowlisted platform), line_click (no destination query), instrument_discovery (allowlisted instrument; dedupe), village_complete (once), session_music_play (only after actual audio feature exists). No false conversion on mere outbound click; key events represent clicks not actual membership. Strip query strings and fragments from reported page location; never send identifiers in params. Verify consent accept/reject/revoke, duplicate events, blocked tags, mobile performance and GA DebugView/Realtime with actual ID. No retroactive access data promised.

## Privacy text for review, not a published claim
After configuration is confirmed: 当サイトでは、利用状況の把握とサイト改善のため、Google Analyticsを使用します。閲覧状況などの情報がCookie等を通じてGoogleに送信される場合があります。アクセス解析への同意は任意であり、設定から変更できます。参加にあたってアクセス解析への同意は必要ありません。Googleのプライバシーポリシー（https://policies.google.com/privacy?hl=ja）をご確認ください。お問い合わせは公式SNSへ。
Finalize based on actual consent implementation, processing/retention settings, operator and applicable requirements before release. Keep third-party Instagram embeds separately disclosed. No assertion of legal compliance.

## Next
Candidate Actions QA with pinned R26 baseline (no production gate change), director review of copy; verify existing GSC and GA4 using owner-controlled browser; then separate approved integration delta with real IDs and privacy UI. Preserve concurrent dancer/performance work, refresh baseline SHA before adopting.
