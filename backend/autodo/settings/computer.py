"""This installation: its name, LAN access and host names (USR-008, CFG-013)."""

from __future__ import annotations

from dataclasses import replace

from autodo.core import auth
from autodo.core.settings import Definition, Invalid, Kind, Value
from autodo.settings import Ctx, Entry
from autodo.settings.backings import Custom, InFile

NAME_DEFAULT = "autodo"


def _name(text: str) -> str:
    if not text.isprintable():
        raise Invalid
    return text


def _hostname(text: str) -> str:
    try:
        return auth.check_hostname(text)
    except auth.Rejected:
        raise Invalid from None


def _get_name(definition: Definition, ctx: Ctx) -> Value:
    return ctx.session.instance_name(ctx.instance.instance_id)


def _put_name(definition: Definition, ctx: Ctx, value: Value) -> None:
    ctx.session.rename_instance(ctx.instance.instance_id, str(value or NAME_DEFAULT), ctx.at)


SETTINGS = [
    Entry(
        Definition(
            "computer.name",
            Kind.TEXT,
            NAME_DEFAULT,
            "This installation",
            "Name of this computer",
            "Shown in the audit log and when you share with another computer.",
            low=1,
            high=auth.MAX_INSTANCE_NAME,
            check=_name,
        ),
        Custom(_get_name, _put_name),
    ),
    Entry(
        Definition(
            "computer.lan",
            Kind.SWITCH,
            False,
            "This installation",
            "Open on the home network",
            "Off: only this computer can open autodo.",
        ),
        InFile(lambda s: s.lan, lambda s, v: replace(s, lan=bool(v))),
    ),
    Entry(
        Definition(
            "computer.hostnames",
            Kind.LIST,
            (),
            "This installation",
            "Names on the certificate",
            "Host names or addresses other devices use to reach autodo. Use local names, such as "
            "laptop.local: any other name makes a new certificate, which each device must trust "
            "again.",
            restart=True,
            check=_hostname,
        ),
        InFile(
            lambda s: s.hostnames,
            lambda s, v: replace(s, hostnames=v if isinstance(v, tuple) else ()),
        ),
    ),
]
