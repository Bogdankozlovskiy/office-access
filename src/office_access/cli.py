import argparse
import sys
from datetime import datetime
from pathlib import Path

from office_access.loader import LoadError, load_buildings
from office_access.model import Badge, Building
from office_access.resolver import Paths, reachable


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="office-access")
    commands = parser.add_subparsers(dest="command", required=True)
    report = commands.add_parser("report", help="which rooms can be reached from the street")
    report.add_argument("directory", type=Path, help="directory of building JSON files")
    report.add_argument("--badge", help="badge id; omit for the public report")
    report.add_argument("--at", type=_parse_at, default=None, help="ISO 8601 datetime, default now")
    args = parser.parse_args(argv)

    at = args.at or datetime.now().replace(second=0, microsecond=0)
    try:
        buildings = load_buildings(args.directory)
    except (LoadError, OSError, KeyError, ValueError) as exc:
        parser.error(f"could not load buildings from {args.directory}: {exc}")
    if not buildings:
        parser.error(f"no building files (*.json) in {args.directory}")

    if args.badge is not None and not any(args.badge in b.badges for b in buildings):
        print(
            f"badge {args.badge!r} is not issued by any building in {args.directory}",
            file=sys.stderr,
        )
        return 1

    sections = []
    for building in buildings:
        badge = building.badges.get(args.badge) if args.badge is not None else None
        if args.badge is not None and badge is None:
            # A badge from another building opens no badge doors here, but its holder can
            # still go wherever someone without a badge can.
            paths = reachable(building, None, at)
            note = "badge not issued here; public access only"
            sections.append(render_report(building, paths, None, at, args.badge, note))
            continue
        sections.append(render_report(building, reachable(building, badge, at), badge, at))
    print("\n".join(sections), end="")
    return 0


def render_report(
    building: Building,
    paths: Paths,
    badge: Badge | None,
    at: datetime,
    badge_id: str | None = None,
    note: str | None = None,
) -> str:
    lines = [_header(building, badge, at, badge_id)]
    if note:
        lines.append(f"  {note}")
    if not paths:
        lines.append("  nothing reachable")
    width = max((len(room_id) for room_id in paths), default=0)
    for room_id, path in paths.items():
        lines.append(f"  {room_id.ljust(width)}  via {' > '.join(path)}")
    return "\n".join(lines) + "\n"


def _header(
    building: Building, badge: Badge | None, at: datetime, badge_id: str | None = None
) -> str:
    if badge is not None:
        who = f"badge {badge.id} ({badge.holder})"
    elif badge_id is not None:
        who = f"badge {badge_id}"
    else:
        who = "public"
    return f"{building.name} ({building.id}) — {who} — {at:%Y-%m-%d %H:%M}"


def _parse_at(text: str) -> datetime:
    try:
        at = datetime.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not an ISO 8601 datetime: {text!r}") from None
    if at.tzinfo is not None:
        raise argparse.ArgumentTypeError(
            f"give the building's local time without an offset: {text!r}"
        )
    return at


if __name__ == "__main__":
    raise SystemExit(main())
