# Bundle index

Pinned public Physis projects included in **physis-suite**, minus `physis-next` and the same engine repo `physis-engine`. The manifest is the auditable index; nothing is vendored unless `physis-suite bundle --fetch` clones it.

| id | repo | kind | vendored | license | pinned sha |
|---|---|---|---|---|---|
| `physis-evidence` | `ilPez00/physis-evidence` | core | yes | Apache-2.0 | `481422f90670…` |
| `physis-core` | `ilPez00/physis-core` | legacy | yes | Apache-2.0 | `ad0d22ec5a1a…` |
| `physis-computer` | `ilPez00/physis-computer` | product | yes | Apache-2.0 | `75dbae809492…` |
| `physis-gate` | `ilPez00/physis-gate` | ci | yes | Apache-2.0 | `6349db4b2370…` |
| `physis-psychopomp` | `ilPez00/physis-psychopomp` | research | yes | Apache-2.0 | `1889c5413062…` |
| `physis-relate` | `ilPez00/physis-relate` | graph | yes | Apache-2.0 | `270c553f220b…` |
| `physis-relate-demo` | `ilPez00/physis-relate-demo` | demo | yes | Apache-2.0 | `d01165dfa9c6…` |
| `physis-world-interface` | `ilPez00/physis-world-interface` | web | yes | Apache-2.0 | `92549fd1d8f6…` |
| `physis-replant` | `ilPez00/physis-replant` | runtime | yes | Apache-2.0 | `5aab0f798c04…` |
| `physis-nas` | `ilPez00/physis-nas` | ops | yes | Apache-2.0 | `585805b36f71…` |
| `physis-ugreen` | `ilPez00/physis-ugreen` | skill | yes | Apache-2.0 | `f3970328a367…` |
| `physis-skill` | `ilPez00/physis-skill` | skill | yes | Apache-2.0 | `db5f702ce510…` |
| `hermes-physis` | `ilPez00/hermes-physis` | plugin | yes | MIT | `85eb19fa0c4e…` |
| `physis-machine-template` | `ilPez00/physis-machine-template` | research | no | not stated | `6f689878cb2b…` |
| `physis-kairos` | `ilPez00/physis-kairos` | research | no | not stated | `c489a061d851…` |
| `physis-euclid` | `ilPez00/physis-euclid` | research | no | not stated | `21453de26744…` |
| `physis-empedocles` | `ilPez00/physis-empedocles` | research | no | not stated | `ea638de09e2f…` |
| `physis-nous` | `ilPez00/physis-nous` | research | no | not stated | `3a15390eb83d…` |
| `physis-logos` | `ilPez00/physis-logos` | research | no | not stated | `993ca747b088…` |
| `physis-pythagoras` | `ilPez00/physis-pythagoras` | research | no | not stated | `306dcdcb41be…` |
| `openplanter-4physis` | `ilPez00/OpenPlanter-4physis` | research | no | not stated in fork | `479773babed3…` |
| `physis-os` | `local:physis-os` | local | no | not public | `local-only` |

## Excluded

- `physis-next` — The active engine (-next), explicitly out of scope for this plugin.
- `physis-engine` — Repository name for the same active engine; out of scope.

## Notes

- Vendoring is opt-in. `physis-suite bundle --fetch` clones each vendored entry at its pinned commit into the data directory; `bundle --check` verifies every entry's vendored state.
- Entries with `vendored: false` are reference/local only and are not fetched. A license that is not stated is never guessed: nothing is vendored or claimed under it.
- `physis-os` is a local workspace (`~/dev/physis-os`), not a public repository. It is listed for context and is not fetched.