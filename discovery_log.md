# Discovery log

EDGAR full-text search, forms=8-K/A, 2019-01-01 to 2026-12-19. A hit is one document; a filing can have several.

| query | reported hits | hits fetched | filings | filings with Item 2.02 |
| --- | --- | --- | --- | --- |
| `"revised earnings release"` | 36 | 36 | 33 | 32 |
| `"corrected press release" OR "corrected earnings release" OR "revised press release"` | 334 | 334 | 304 | 243 |
| `"typographical error" OR "clerical error" OR "inadvertent error"` | 755 | 755 | 721 | 197 |
| union | | | 976 | 406 |

## Pagination

`from` is an offset; each page returns at most 100 hits. A query is complete when every page but the last is full and no hit id repeats.

- `"revised earnings release"`: page sizes [36]; 36 hits, 36 distinct ids.
- `"corrected press release" OR "corrected earnings release" OR "revised press release"`: page sizes [100, 100, 100, 34]; 334 hits, 334 distinct ids.
- `"typographical error" OR "clerical error" OR "inadvertent error"`: page sizes [100, 100, 100, 100, 100, 100, 100, 55]; 755 hits, 755 distinct ids.
