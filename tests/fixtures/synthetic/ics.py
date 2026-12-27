"""Synthetic calendar files, as an invitation carries them (example.com only; constitution P2)."""

from __future__ import annotations

AMSTERDAM = ";TZID=Europe/Amsterdam"


def calendar(*events: str, method: str = "REQUEST", zones: str = "") -> bytes:
    head = f"BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//Example//EN\nMETHOD:{method}\n{zones}"
    return (head + "".join(events) + "END:VCALENDAR\n").replace("\n", "\r\n").encode()


def event(title: str, *lines: str, uid: str = "one@example.com", sequence: int = 0) -> str:
    said = "\n".join(
        (
            f"UID:{uid}",
            f"SEQUENCE:{sequence}",
            f"SUMMARY:{title}",
            "ORGANIZER;CN=Anna Example:mailto:anna@example.com",
            *lines,
        )
    )
    return f"BEGIN:VEVENT\n{said}\nEND:VEVENT\n"


def invitation(
    title: str, *lines: str, uid: str, sequence: int = 0, method: str = "REQUEST"
) -> bytes:
    """One event of the organiser ``Anna Example``, its times and more given as whole lines."""
    return calendar(event(title, *lines, uid=uid, sequence=sequence), method=method)
