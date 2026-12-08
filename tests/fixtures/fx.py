"""A stand-in for the ECB data API (finance/fx-rates): synthetic CSV answers and a transport that
records every request that reaches it. Every rate is synthetic."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

import httpx2

from autodo.adapters.fx.ecb import EcbRates

HEADER = "KEY,FREQ,CURRENCY,CURRENCY_DENOM,EXR_TYPE,EXR_SUFFIX,TIME_PERIOD,OBS_VALUE"


def csv(rows: Iterable[tuple[str, str, str]]) -> bytes:
    """``(currency, day, rate)`` rows as the ECB's ``csvdata`` with ``detail=dataonly``."""
    lines = [HEADER]
    lines += [f"EXR.D.{c}.EUR.SP00.A,D,{c},EUR,SP00,A,{day},{rate}" for c, day, rate in rows]
    return ("\n".join(lines) + "\n").encode()


MARCH = csv(
    [
        ("USD", "2027-03-30", "1.0810"),
        ("USD", "2027-03-31", "1.0800"),
        ("GBP", "2027-03-30", "0.8510"),
        ("GBP", "2027-03-31", "0.8500"),
    ]
)


@dataclass
class Network(httpx2.BaseTransport):
    """Answers each request with the next queued response, or the last one; records requests."""

    answers: list[httpx2.Response] = field(default_factory=list)
    requests: list[httpx2.Request] = field(default_factory=list)

    def serve(self, *answers: httpx2.Response | bytes) -> Network:
        self.answers = [
            a if isinstance(a, httpx2.Response) else httpx2.Response(200, content=a)
            for a in answers
        ]
        return self

    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        return httpx2.Response(answer.status_code, headers=answer.headers, content=answer.content)


def ecb(network: Network) -> EcbRates:
    return EcbRates(network, timeout_s=5)
