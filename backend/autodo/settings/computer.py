"""This installation: name, LAN and tailnet access, host names (USR-008, CFG-013, WEB-006)."""

from __future__ import annotations

from dataclasses import replace

from autodo.core import auth
from autodo.core.settings import Code, Definition, Invalid, Kind, Refused, Value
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


def _get_tailnet(definition: Definition, ctx: Ctx) -> Value:
    current = ctx.file.current
    return None if current is None else current.tailnet


def _put_tailnet(definition: Definition, ctx: Ctx, value: Value) -> None:
    """Open on the tailnet only with a Tailscale key to do it with (WEB-006.b)."""
    on = bool(value)
    if on and ctx.session.tailscale_key() is None:
        raise Refused(Code.NO_TAILSCALE_KEY)
    ctx.file.put(replace(ctx.file.get(), tailnet=on))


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
            "computer.tailnet",
            Kind.SWITCH,
            False,
            "This installation",
            "Open on your tailnet",
            "On: your devices on your Tailscale network open autodo from anywhere, with your "
            "login. Needs the Tailscale key in Connections.",
        ),
        Custom(_get_tailnet, _put_tailnet),
    ),
    Entry(
        Definition(
            "computer.hostnames",
            Kind.LIST,
            (),
            "This installation",
            "Names on the certificate",
            "Host names or addresses other devices use to reach autodo. Use local names, such as "
            "laptop.local, or the ts.net name when Tailscale on this computer serves autodo: any "
            "other name makes a new certificate, which each device must trust again.",
            restart=True,
            check=_hostname,
        ),
        InFile(
            lambda s: s.hostnames,
            lambda s, v: replace(s, hostnames=v if isinstance(v, tuple) else ()),
        ),
    ),
]
