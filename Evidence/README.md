# NetPulse Hands-on Evidence

Screenshots were captured from the running applications, not from mockups. Hands-on 3 through 6 were run against isolated copies with separate SQLite databases; demo devices are not real network equipment.

| Exercise | Evidence | Source |
| --- | --- | --- |
| Hands-on 1 | [API inventory](Hands-on-1/api-inventory.png) | `hands-on-1` branch |
| Hands-on 2 | [Device summary](Hands-on-2/api-summary.png) | `hands-on-2` branch |
| Hands-on 3 | [SQLite-backed inventory](Hands-on-3/sqlite-inventory.png) | `hands-on-3` branch |
| Hands-on 4 | [Request tracing response](Hands-on-4/request-tracing.png) | Root logging project on `hands-on-5` |
| Hands-on 5 | [Dashboard](Hands-on-5/dashboard.png) | `Hands-on-5` on `hands-on-5` |
| Hands-on 6 | [Dashboard](Hands-on-6/dashboard.png), [filtered inventory](Hands-on-6/filtered-inventory.png) | `Hands-on-6` on `hands-on-6` |
| Hands-on 7 | [Dashboard, API, tests and seed output](Hands-on-7/evidence/README.md) | Existing evidence from `hands-on-7` |
| Hands-on 8 | [Dashboard, filters, tests and seed](../Hands-on-8/evidence/) | `Hands-on-8` on `main` |

[Test screenshot](test-results.png) and [test transcript](test-results.txt) show the verification runs for Hands-on 1 through 6. Hands-on 4 was run with `pytest -q tests` because running unqualified `pytest` from its repository root also collects the nested Hands-on 5 tests, causing import collisions. The 3–6 suites reported one dependency deprecation warning each.

Hands-on 8's Admin and Add Device screenshots are still outstanding: an administrator must be created interactively as described in its [setup instructions](../Hands-on-8/README.md). No credentials or local databases are included in this repository.