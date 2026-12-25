# Arcane Supplies

Keep a magic shop for a week. Each day is short and busy: customers queue at the
counter, each wanting one ware, and you sell it from the shelves at their offer, haggle
for more (push past what they'll pay and they leave in a huff), rush a crate when a
shelf runs dry, or turn them away. Your customers are the mage guild, the townsfolk and
the town guard, and each faction's standing rises when you serve it and falls when its
people walk out: the better it thinks of the shop, the more of them come and the more
they pay. In the evening, untimed, you choose what goes on the shelves, order crates for
the morning (cheaper than a rush), and decide whether to buy from the smuggler who
sometimes calls. Hooded strangers pay well for shadow dust and cursed relics, but every
illicit sale raises the heat, and a guard at the counter while it's high inspects the
shelves. Seven days make the week; the score is the coin made. Weeks kept raise your
level, which opens more shelves and dearer wares. Classic, the single day of the old
Storefront, is a mode beside it.

Free, offline and private: no accounts, servers or tracking. For Windows, Linux and
Android. It's also a game in [Number Go Up](https://github.com/MrJimmmySmitts/number-go-up),
which imports it. The design: [docs/design.md](docs/design.md).

## Play

- **Desktop:** download the zip (Windows) or tar.gz (Linux) from the
  [releases](https://github.com/MrJimmmySmitts/arcane-supplies/releases), unpack it anywhere,
  and run `Arcane Supplies`. Or, with Python 3.11+,
  `python -m pip install -r requirements/app.txt -e .` then `python -m arcanesupplies`
  (`--light` for the light theme).
- **Android:** install the APK from the releases (allow installing from your browser
  or files app when asked).

By day: ← and → pick a shelf, Enter sells from it, ↑ haggles, ↓ rushes a crate and X
turns the customer away; or click a shelf, Haggle, Rush or Turn away. In the evening: ↑
changes the picked shelf's ware (or click it; right-click goes back), ↓ orders a crate,
X buys from the smuggler, and Enter opens the shop. Space pauses; Esc quits. On the
phone, tap the same things.

Your progress is kept in `save.json`: `%APPDATA%\ArcaneSupplies` on Windows,
`~/.local/share/arcanesupplies` on Linux, the app's own storage on Android.

## Work on it

The tasks are in `Taskfile.yml` ([taskfile.dev](https://taskfile.dev)): `task --list`.

| When | Task |
| --- | --- |
| Once | `task setup` (the game editable, the libraries at their tag, the tools) |
| Changing a library too | `task setup:kits` (alloworld-kits beside this repository, editable) |
| While working | `task fix`, `task test -- -k name`, `task preview` (a throwaway save), `task phone` (the phone's screen in a window) |
| Changing code that should change nothing in play | `task record` before, `task record:check` after: 134 scenes, and which play or look different (`tools/scenes.py`) |
| After changing the controls, or adding a shelf or button | `task design` (AlloEngine renews its parts of [docs/design.md](docs/design.md); the rest is written by hand, in the same nine sections) |
| Before every commit | `task check` |
| Builds | `task build:desktop`, `task build:android` (on Windows, an administrator's PowerShell) |

### Layout of the `arcanesupplies` package

| Module | What's in it |
| --- | --- |
| `week/` | The Week (no toolkit, like everything but the apps): `wares` (the ten wares, the factions, what a level opens), `shop` (coin, stock, shelves, standings, heat, crates), `customers` (who comes in, what they want and pay), `day` (a day's trading and the guard's inspections), `smuggler`, `layout` (where things sit, wide and upright) and `game` (the seven days and the evenings between) |
| `classic/` | Classic: the old Storefront's single day (`store`), what it deals in (`goods`) and its layout |
| `shopkeeper`, `modes`, `progress` | Who keeps the shop (their level), the Week and Classic and `make()`, and experience from days traded and trust earned, and levels |
| `palette` | The light and dark themes |
| `drawing/` | The shop as hudkit pages, drawn through sketchkit's `Sketch`: a shelf or a button is a piece that draws itself and answers a press. `parts` (a shelf, bars, the standings), `day`, `evening` (and the week's end), `week` (the page it's on, drawn and pressed), `said` (the notes' words), `classic`, `game` (either) |
| `save`, `ledger` | The save file (checked as it's read), and noting a finished game in it |
| `words` | What's said: a finished game, the shopkeeper's level, the records |
| `spec`, `keeper` | The game as arcadeshell's screens show it, and the host they're given over the save |
| `embed` | All another app (Number Go Up) takes, in one place: the game without the standalone save, keeper or apps (`tests/test_embed.py` checks it loads no toolkit) |
| `app` | The game standing alone, as arcadeshell's `App`: its title, colours, save, level and records, and the same upright for the phone |
| `desktop/`, `phone/` | Opening that in arcadeshell's window (Qt) and phone screen (Flet) |

The libraries are from [alloworld-kits](https://github.com/MrJimmmySmitts/alloworld-kits),
asked for by version range in `pyproject.toml` (any release in it will do, so an app
takes a kits fix without waiting for this game) and pinned by tag in
`requirements/libs.txt`, the one tested here (v0.63.0): `arcadekit` (the game
core), `sketchkit` (drawing), `arcadeshell` (the game's screens on the desktop and
the phone, and the records popped up after a game that wins or places; it brings
`menukit`, `settingskit` and `hudkit`, pinned beside it), `savekit` (the
save: where it's kept, written whole, checked when read) and `recordkit` (the records: a
top 10 of scores in each mode).

### Releases

Bump the version in `pyproject.toml` and `mobile/pyproject.toml` (a test checks they
agree), commit, then push a tag such as `v0.2.0`: the Release workflow builds the
downloads and makes a draft release to check and publish. The APK is signed with the
upload key in the repository's Actions secrets (`ANDROID_UPLOAD_KEYSTORE_BASE64`,
`ANDROID_UPLOAD_KEY_ALIAS`, `ANDROID_UPLOAD_KEYSTORE_PASSWORD`,
`ANDROID_UPLOAD_KEY_PASSWORD`); without them it's debug-signed. A phone installs
that, but each build is signed with a different key, so it can't update one already there.

## Licence

Proprietary: © 2026 AlloWorld, all rights reserved. See [LICENSE](LICENSE) for the end-user licence.
