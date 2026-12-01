# Hitokoto corpus provenance

- Upstream: [hitokoto-osc/sentences-bundle](https://github.com/hitokoto-osc/sentences-bundle)
- Pinned commit: `1ecfe5ac1550ac928396c80153efa3d342198b02`
- Files: `sentences/b.json`, `sentences/d.json`, `sentences/h.json`, `sentences/k.json`
- Categories: manga, literature, film/TV, philosophy
- Upstream base rows: 111, 2,015, 198, and 307 respectively (2,631 total)
- Local derivative reviewed on 2026-12-01: 102, 1,912, 195, and 295 rows respectively (2,504 total); 2,339 records meet the application's length/source rules
- Local changes: 174 retained records corrected or cleaned; 63 unresolved records and 64 duplicate copies removed. Original UUIDs are retained. See `docs/corpus-curation-2026-12-01.md` (portable package: `Documentation/corpus-curation-2026-12-01.md`)
- `data/hitokoto/CURATION.json` preserves original and curated SHA-256 values, reviewed counts, removed UUIDs, and corrected field values; upstream acceptance of these local changes is not implied
- License stated by upstream: AGPL-3.0; the exact license text is included with the bundled data
- Upstream cautions that the sentences' copyrights are not wholly held by Hitokoto

The application reads the four JSON files locally and does not make runtime network requests. Records retain their `type` and `uuid`; locally reviewed `hitokoto`, `from`, and `from_who` fields may differ from upstream. Calendar pages and the `source` manifest field do not show `type`; they show non-generic `from` and available `from_who` values, separated by ` · `. Generic source labels such as `名人名言`, `网络`, `佚名`, and `某电视剧` are omitted; quotes left without any attribution are not used. The manifest preserves the upstream UUID in `quote_id`. Each UUID can be checked at `https://hitokoto.cn?uuid=<UUID>`; that upstream result can differ from this local derivative.

The separate `data/hitokoto/DAILY_ADVICE.json` is local editorial material, not part of the upstream sentence bundle and not a calendar/fortune database. It associates advice with exact current quote text and attribution snapshots, keyed by the original UUID and SHA-256; this prevents altered or removed quote records from inheriting an unrelated pairing. Its provenance, pairing-method limits, layout review, CSV behavior, and rights note are documented in `docs/daily-advice.md`.

Only records with an allowed category, a non-empty source, and a 4–58 character sentence are eligible for calendar selection. Duplicate detection ignores punctuation, whitespace, symbols and underscores; matching sentences are used only once. These category names do not guarantee that every sentence is an excerpt from a printed book. Review the upstream AGPL terms and individual quotation rights before public or commercial redistribution.
