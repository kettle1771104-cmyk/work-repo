# Offline sitemap checks (#9) — 2026-12-04 JST

Local Python standard-library CLI. No network, remote URL access or execution. Use already acquired files from an approved route:
`python3 tools/sitemap_check.py sitemap.xml --url https://example.com/docs/sitemap.xml --robots robots.txt`
For text sitemap: add `--format text`.

Checks UTF-8, XML structure and namespace, one direct loc per URL, absolute URL and conservative same-origin/directory scope, duplicates, entry and input-size limits; robots Sitemap declarations are compared separately. DTD/entity declarations are rejected before parsing; no external entity resolution. Reports counts and SHA-256, not listed URLs. 5 MiB local tool cap (smaller than protocol limit), 50,000 entries, 500 KiB robots input. Sitemap index and compression are unsupported. No full XSD, complete URL canonicalization, robots rule evaluation, cross-site ownership verification or crawler impersonation. Conservative scope warnings are review, not necessarily invalid: Search Console submissions and verified cross-site sitemaps can have different scope. Local inspection never establishes actual crawler access, indexing or demand. CLI exit code refers to sitemap status, not robots declaration status. JSON robots field reports declaration only and crawl_permission=not_checked.

Suggested operational sequence: collect status/MIME/redirect/hash using approved network route and compare with deployed source; inspect saved XML/text and robots declaration; verify exact Search Console property, last read/status and URL inspection using account-approved access. If needed, verify actual crawler requests from authorized server logs. A Googlebot-looking UA is not evidence of Googlebot. Don't change authentication, submit sitemap automatically or bypass access limits.

Sources: https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap and https://developers.google.com/crawling/docs/robots-txt/robots-txt-spec ; Context7 Python XML parsing docs.

Local test-first: stub run 12 tests, failures=19/errors=1 (subtests); implementation 12/12 passed. Remote regression pending. Static dependency assets and network/robots permission integration remain open. No independent security review.
