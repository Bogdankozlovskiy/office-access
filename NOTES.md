# Notes

Keep this short. Bullet points are fine.

## What I found and fixed

One commit per topic; every fix comes with a test that failed before the change.

- **Open doors refused visitors without a badge** (`rules.allows`): the `badge is None` check ran
  before the `open` check, so the public report was empty for every building. Swapped the order.
  Expired badges still pass open doors (`valid_until` only stops badge doors).
- **Reachability cache shared results between buildings** (`resolver.reachable`): keyed by
  `(badge, time)`, so North Tower got The Annex's result. It also handed out the cached dict
  itself, so a caller that changed a result corrupted later calls. **Removed** rather than
  re-keyed: a CLI asks each building once, so it never hits. Tests cover both behaviours.
- **One-way doors worked both ways** (`resolver._walk`): `two_way` was never read. The North
  Tower fire exit let the public into lobby and cafe, and let staff skip `courtyard-lobby`.
- **Hours included the end minute** (`rules.within_hours`): `08:00-18:00` was open at 18:00.
- **Hours crossing midnight never matched**: `22:00-06:00` was always closed, so night cleaners
  could not reach the plant room. The old night-shift test compared `allows()` with
  `within_hours()`, which `allows()` calls, so it passed with both broken; it now asserts values.
- **Room ids were case-sensitive** (`loader`): `annex.json` uses `Lobby` and `lobby`, giving two
  disconnected nodes. Room ids and door ends are now case-folded. Badge ids stay case-sensitive.
- **A badge from another building got less access than no badge** (`cli`): The Annex printed only
  "badge not issued here" for `HID-1001`, though anyone can walk into its server room.
  Under-reporting is the dangerous direction for this tool. It now shows public rooms with
  "public access only". A badge unknown to every building is still an error (exit 1). The
  existing `test_badge_report` looked for "server-room" in the whole output; it meant North
  Tower, and now checks only that section.
- **Open doors silently ignored `hours` and `groups`** (`loader`): `{"type": "open", "hours":
  ...}` stayed open all night, against the author's intent. Now a `LoadError`. Tests pin that
  open doors and the public report do not depend on time.
- **Loader validation**: doors to unknown rooms (a typo created a phantom room), duplicate room
  ids (incl. case-only), duplicate building ids across files, badge doors with no `groups` (or an
  empty list; such a door admits nobody, a wall), a room with the reserved id `street` (in any
  case; it merged with the street: it vanished from reports and its doors counted as street
  doors), a `valid_until` with a UTC offset (README says no offsets and `--at` already rejects
  them; it loaded, then crashed the report with a `TypeError` traceback). All raise `LoadError`.
- **Wrong JSON shape crashed or slipped through** (`loader`): a missing field or a field of the
  wrong type (`rooms` as a string or `null`, a bad `hours` or `valid_until`) ended in a
  traceback. Worse, some were accepted: `"groups": "staff"` became the groups `s`, `t`, `a`,
  `f`, and `"two_way": "no"` made a one-way door two-way (a non-empty string is true).
  Every field is now type-checked on load: a `LoadError` naming the place and the field.
- **Load errors did not name the file** (`loader`): with several buildings, "door 'd' leads to
  unknown room" did not say which file. Errors, invalid JSON included, now start with it.
- **Tooling** (separate commits): ruff, flake8, mypy `--strict` and bandit pass locally and in
  CI. GitHub Actions also runs gitleaks, and pytest plus the README commands on Linux, macOS and
  Windows with Python 3.12 and 3.13; all green. README asks about Windows: the tests and README
  commands pass there in CI; I have not tried it on a Windows machine myself. Tests also pass
  locally on macOS with Python 3.14. `ruff format` is one mechanical commit.

## What I found and chose not to fix, and why

- **`test_vault_is_public_via_open_kitchen_door`**: `xfail(strict=True)`, code unchanged. It
  contradicts README: the vault is behind two badge doors, and passing it would list a locked
  vault as public. See questions.
- **The Annex server room is public**: that is the data, not the code; the tool reports it right.
- **Default `--at` uses the machine's clock and zone**: on a UTC server a Warsaw report is one or
  two hours off. Left alone because README documents "default now". Badge hours as wall-clock
  time are fine. Edge case: a `valid_until` in the repeated autumn hour is ambiguous.
- **Setup on macOS**: with the repo in an iCloud-synced folder (Desktop, Documents), macOS sets
  the `hidden` flag on everything in `.venv`, and Python 3.13+ skips hidden `.pth` files, so
  `uv run` fails with `ModuleNotFoundError: office_access`. Not a repo bug; workaround: keep the
  repo outside iCloud, or put the venv in `.venv.nosync` with `.venv` symlinked to it.

## Questions I would ask the team before changing anything

- Is there really a "site policy" that a room counts as public when its own door is open? If so,
  it is a separate report, not part of the public one.
- Should a badge from another building get public access (what I did) or none?
- Do buildings need public opening hours ("lobby open 08:00-20:00")? That would be a new rule
  type (open within hours), not a change to `open`.
- Was the cache meant for a long-running service? Then I would bring it back there: keyed by
  building, returning copies, clearable.
- One time zone for all buildings, and does it run on servers? If not / yes, I would add an IANA
  `timezone` per building and compute the default `--at` in it.

## How I used AI tools, and what I checked by hand

- Used Claude (with access to the repo) to read and explain the code, find bugs, and write tests
  and fixes one bug per commit. Each test was run against the old code first to see it fail.
- Claude also diagnosed and fixed the macOS venv problem above.
- Decisions I made myself: xfail the vault test; keep badge ids case-sensitive; remove the cache
  rather than re-key it (I had it re-keyed first); give a foreign badge public access; reject
  open doors with hours or groups.
- Checked by hand: ran every README command and badge/time combination against the door graph
  worked out on paper (public, staff, night cleaner, expired visitor, both ACME badges).
- What the tool got wrong: one test matched an error message with the wrong case, and its
  test-and-commit command hid pytest's exit status, so that commit went in red. Caught on the
  next run and amended.
