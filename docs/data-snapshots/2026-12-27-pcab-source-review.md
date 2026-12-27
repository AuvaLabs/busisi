# PCAB source review, 27 December 2026

The official grid returned 18,102 rows. Busisi could check 18,101 license
numbers. Record 132385 for JIBRAN CONSTRUCTION displays `C` in the license
number field on both the grid and the
[official detail page](https://pcab.construction.gov.ph/verify/checklicense.php?licid=132385).
That page reports a valid license. Busisi holds the row out of license matching
until PCAB supplies a usable number. The monitor checks the exact held record
and flags any change. The separate contractor verification parser still
requires a numeric license number.

## Record checks

The 18 December grid passed the previous source audit. Its SHA-256 is
`b2a69ebbf70c11c2f5541c0b0bd43a7ac764e3d4150924044294b10fd71cccd0`.
The 27 December grid has SHA-256
`cba4aef9f96a423c08434622098268edd0240822d0fdb77f217e644f8381e851`.
The detail page for record 132385 has SHA-256
`8b44f3cbfb3fcd230e1f007e7925889cd5dced04dd0ee983c9dbab115402b091`.

The comparison started with 18,475 rows. Of the 680 missing rows, 675 had
validity dates on or before 27 December. The five rows with later dates still
had valid official detail pages. Three retained rows changed. Two had updated
firm names and one had a changed authorized managing officer field. The
official detail pages confirmed the firm names, license numbers and validity
dates. The detail check covers those fields and the license status.

| PCAB record | Grid change | Detail page SHA-256 |
| --- | --- | --- |
| 116453 | Missing | `b88d63b447c6f96631a5e0b703803bb84b2d7275650744f660cd6a6e98b12d4f` |
| 123453 | Missing | `d38cfda45ab44b01932730a8de4a906e41a53d0fc1399896fa2ef5fc469d68c8` |
| 125458 | Missing | `1267851b176b80257f8048357560ddd4a02205bb457fb20b1cb27f92c619aabf` |
| 129223 | Missing | `00681c9939a1678679b46fad77d66e18e0616d1714b25c4fb1f7017d5794c180` |
| 130427 | Missing | `8219a954ed9e0306eb57fbb8385da927e5dd9c3783451cedb098c30a3bcdd0fe` |
| 127884 | Firm name | `b7cf9e4f428a63bca9dcdf334a91d2b27f5043f4dd43b68c8956c2cf6a871516` |
| 131924 | Firm name | `3c50f05f735a96076a3d00ab6901ac7aa1b59cd2e5ac8947f35e46f8f6e225ac` |
| 132213 | Managing officer | `c006f18d127a09c4eb4242836234b0bbfb1d749f243c1c5cb03c917928665080` |

The reviewed minimum is 17,795 usable rows after subtracting the 680 removals.
The 306 new usable rows bring the current count to 18,101. All 18 previously
required detail checks remain in place alongside the eight new checks. A
shorter grid, a changed held record or a failed detail check requires review.
