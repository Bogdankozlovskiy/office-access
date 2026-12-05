from datetime import datetime, time

from office_access.model import Badge, Hours, Rule


def within_hours(hours: Hours, at: time) -> bool:
    return hours.start <= at <= hours.end


def allows(rule: Rule, badge: Badge | None, at: datetime) -> bool:
    if rule.kind == "open":
        return True
    if badge is None:
        return False
    if badge.valid_until is not None and at >= badge.valid_until:
        return False
    if not badge.groups & rule.groups:
        return False
    if rule.hours is not None and not within_hours(rule.hours, at.time()):
        return False
    return True
