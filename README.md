# office-access

A small command-line tool that answers one question about a building: **who can reach which
rooms from the street, and through which doors?** You describe a building as JSON (rooms,
doors, badges), and the tool reports which rooms a visitor can get to at a given time.

## Setup

You need Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run pytest
uv run office-access report fixtures --at 2026-03-02T10:00
uv run office-access report fixtures --at 2026-03-02T10:00 --badge HID-1001
```

Tested on macOS and Linux. It should work on Windows; if it does not, tell us. That is useful
to know and is not held against you.

## The model

- **Building**: the unit everything lives in. A building has rooms, doors and badges. Room IDs
  are unique within a building, not across buildings: two buildings may both have a
  `server-room`.
- **Street**: the public space outside every building. Everyone is on the street, with or
  without a badge. In door definitions it is written as `street`.
- **Room**: a node in the building, with an `id` and a human-readable `name`.
  Room IDs are case-insensitive: `Lobby` and `lobby` are the same room.
- **Door**: connects two rooms, or the street and a room. Doors are two-way unless
  `two_way` is `false` (turnstiles, fire exits). Every door has a rule:
  - `open`: anyone can pass, badge or not.
  - `badge`: a badge that holds **any** of the listed `groups` can pass, optionally only
    within `hours`. Hours are written `"HH:MM-HH:MM"`: from the start up to, but not
    including, the end (`"08:00-18:00"` closes at 18:00 exactly). They may cross midnight
    (`"22:00-06:00"` means ten at night until six in the morning).
- **Badge**: a card someone carries. It has an `id`, a `holder`, an `issuer`, a list of
  `groups`, and optionally `valid_until`, from which moment it no longer opens badge doors.
  Times in the files and on the command line are the building's local time, without an offset.
- **Reachability**: a room is reachable at time *t* if there is a sequence of doors from the
  street to the room, each of which the visitor may pass at *t*.
- **The public report** (no `--badge`) lists the rooms reachable with no badge at all. It is
  the headline output of the tool.

### File format

One JSON file per building in a directory:

```json
{
  "id": "annex",
  "name": "The Annex",
  "rooms": [{"id": "lobby", "name": "Lobby"}, {"id": "meeting-room", "name": "Meeting room"}],
  "doors": [
    {"id": "street-lobby", "from": "street", "to": "lobby", "rule": {"type": "open"}},
    {"id": "lobby-meeting", "from": "lobby", "to": "meeting-room", "two_way": true,
     "rule": {"type": "badge", "groups": ["staff"], "hours": "08:00-18:00"}}
  ],
  "badges": [
    {"id": "HID-9001", "holder": "Ama Mensah", "issuer": "hid", "groups": ["staff"],
     "valid_until": "2027-01-01T00:00:00"}
  ]
}
```

`two_way`, `hours` and `valid_until` are optional.

Field notes:

- `rooms[].id`: case-insensitive; `Lobby` and `lobby` are the same room.
- `doors[].from` / `doors[].to`: a room id, or `street`.
- `badges[].id`: exactly as printed on the card, and case matters. Cards from the `acme`
  issuer encode the card batch in letter case, so `ACME-7F3A` and `ACME-7f3a` are different
  cards held by different people.

## Your task

This repo has issues. Find the ones you think matter and fix them. We are not telling you what
or how many.

Budget about two hours. We do not expect everything to be fixed. We care more about what you
chose and why than about volume.

Use AI tools freely. Use whatever you would use at work.

When you are done, submit a link to a fork or branch, or a zip, together with `NOTES.md`
filled in.

The interview that follows is about this work. We will go through your changes and your notes
with you in detail and ask you to explain them: what you changed, why, what you left alone, and
what your tools did on your behalf. Know your submission well.
