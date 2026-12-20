from __future__ import annotations

import errno
import struct
import types

import pytest

from firebreak.mediatek import bl2
from firebreak.ui import FatalError

IMAGE = b"\xd0\x0d\xfe\xed" + b"a" * 8201


class Port:
    def __init__(
        self,
        image: bytes,
        *,
        bad_checksum: bool = False,
        prefix: bytes = b"",
        short_at: int | None = None,
        silent: int = 0,
    ) -> None:
        self.image = image
        self.sent = []
        self.short_at = short_at
        self.silent = silent
        self.flushes = 0
        self.reply = bytearray(
            prefix
            + bytes(v ^ 255 for v in (0xA0, 0x0A, 0x50, 0x05))
            + b"\xd7"
            + struct.pack(">III", 0x200000, len(image), 0)
            + b"\0\0"
            + (b"xx" if bad_checksum else bl2.checksum(image))
            + b"\0\0\xd5\xff\xff\xff\xff\0\0"
        )

    def flush(self) -> None:
        pass

    def read(self, _count: int) -> bytes:
        if self.silent > 0:
            self.silent -= 1
            return b""
        taken = bytes(self.reply[:1])
        del self.reply[:1]
        return taken

    def reset_input_buffer(self) -> None:
        self.flushes += 1

    def write(self, data: bytes) -> int:
        self.sent.append(data)
        return 0 if len(self.sent) == self.short_at else len(data)


@pytest.fixture(autouse=True)
def ticking_clock(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    now = [0.0]

    def monotonic() -> float:
        now[0] += 0.1
        return now[0]

    monkeypatch.setattr(bl2.time, "monotonic", monotonic)
    monkeypatch.setattr(bl2.time, "sleep", lambda _: None)
    return now


def denied_listener(
    monkeypatch: pytest.MonkeyPatch, *, opens: bool = False, present: int
) -> list[str]:
    port = types.SimpleNamespace(device="/dev/ttyACM0", pid=0x2000, vid=0x0E8D)
    looked: list[str] = []

    def comports() -> list[object]:
        looked.append("look")
        return [port] if len(looked) <= present else []

    def opened(*_args: object, **_kwargs: object) -> str:
        if opens and len(looked) > 1:
            return "port"
        raise bl2.serial.SerialException(errno.EACCES, "Permission denied")

    monkeypatch.setattr(bl2.sys, "platform", "linux")
    monkeypatch.setattr(bl2.serial.tools.list_ports, "comports", comports)
    monkeypatch.setattr(bl2.serial, "Serial", opened)
    monkeypatch.setattr(bl2.time, "sleep", lambda _: None)
    return looked


def test_a_start_nobody_echoed_is_tried_again_inside_the_window() -> None:
    port = Port(IMAGE, silent=4)
    bl2.upload(port, IMAGE, window=True)
    assert port.sent[:3] == [b"\xa0", b"\xa0", b"\x0a"]
    assert port.flushes == 1
    assert b"".join(port.sent[9:-2]) == IMAGE


@pytest.mark.parametrize(
    argnames=("window", "starts", "said", "waited"),
    argvalues=[
        (False, 1, "1 try", (10, 11)),
        (True, bl2.START_ATTEMPTS, "6 tries", (3, 4)),
    ],
    ids=["one-read", "window"],
)
def test_a_start_nobody_echoes_is_given_up_on_after_its_wait(
    *,
    said: str,
    starts: int,
    ticking_clock: list[float],
    waited: tuple[int, int],
    window: bool,
) -> None:
    port = Port(IMAGE)
    port.reply.clear()
    with pytest.raises(FatalError, match=rf"{said}, the last answering nothing\)"):
        bl2.upload(port, IMAGE, window=window)
    assert port.sent == [b"\xa0"] * starts
    assert port.flushes == starts - 1
    # Outside the window one read waits the ten seconds it always did; inside, six
    # half-second tries come to three
    assert waited[0] <= ticking_clock[0] < waited[1]


def test_a_start_nobody_echoes_is_reported_with_what_came_instead(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    port = Port(IMAGE)
    monkeypatch.setattr(port, "read", lambda _count: b"\x01")
    with pytest.raises(FatalError, match=r"the last answering \.\.\. (01 ){15}01\)"):
        bl2.upload(port, IMAGE)
    assert port.sent == [b"\xa0"]


@pytest.mark.parametrize("window", [False, True])
def test_a_start_reads_past_stray_bytes_and_traces_each_exchange(window: bool) -> None:
    port = Port(IMAGE, prefix=b"\x01\x02")
    lines = []
    bl2.upload(port, IMAGE, trace=lines.append, window=window)
    assert port.sent[-2:] == [b"\xd5", b"\xff" * 4]
    assert lines[:6] == ["tx a0", "rx 01 02 5f", "tx 0a", "rx f5", "tx 50", "rx af"]
    assert lines[-5:] == [
        "tx d5",
        "rx d5",
        "tx ff ff ff ff",
        "rx ff ff ff ff",
        "rx 00 00",
    ]


def test_a_start_that_is_answered_late_is_still_waited_ten_seconds_for() -> None:
    # What one read always waited outside the window, where six half-second tries would
    # have given up: four seconds of silence go by before the echo
    port = Port(IMAGE, silent=40)
    bl2.upload(port, IMAGE)
    assert port.sent[:2] == [b"\xa0", b"\x0a"]
    assert port.flushes == 0
    assert b"".join(port.sent[8:-2]) == IMAGE
    with pytest.raises(FatalError, match="6 tries"):
        bl2.upload(Port(IMAGE, silent=40), IMAGE, window=True)


def test_invalid_image_and_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    port = Port(b"bad")
    with pytest.raises(FatalError, match="Invalid"):
        bl2.upload(port, b"bad")
    clock = iter([0, 11])
    monkeypatch.setattr(bl2.time, "monotonic", lambda: next(clock))
    with pytest.raises(FatalError, match="timed out"):
        bl2.read(port, 1)


def test_listener_filters_ports_and_recovers_from_open_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ports = [
        types.SimpleNamespace(device="/dev/cu.test", pid=0x2000, vid=0x0E8D),
        types.SimpleNamespace(device="/dev/tty.test", pid=0x2000, vid=0x0E8D),
    ]
    monkeypatch.setattr(bl2.sys, "platform", "darwin")
    monkeypatch.setattr(bl2.serial.tools.list_ports, "comports", lambda: ports)
    calls = []

    def opened(*args: object, **_kwargs: object) -> str:
        calls.append(args)
        if len(calls) == 1:
            raise OSError
        return "port"

    monkeypatch.setattr(bl2.serial, "Serial", opened)
    assert bl2.listen().port == "port"
    assert calls == [("/dev/cu.test",)] * 2
    monkeypatch.setattr(bl2.sys, "platform", "linux")
    with pytest.raises(FatalError, match="Multiple preloader"):
        bl2.listen()
    monkeypatch.setattr(bl2.serial.tools.list_ports, "comports", list)
    clock = iter([0, 1, 46])
    monkeypatch.setattr(bl2.time, "monotonic", lambda: next(clock))
    with pytest.raises(FatalError, match="No preloader"):
        bl2.listen()


def test_listener_leaves_a_dead_port_alone_until_it_has_gone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    dead = types.SimpleNamespace(device="/dev/ttyACM0", pid=0x2000, vid=0x0E8D)
    fresh = types.SimpleNamespace(device="/dev/ttyACM1", pid=0x2000, vid=0x0E8D)
    listings: list[list[object]] = [[dead], [dead, fresh]]
    opened: list[tuple[object, ...]] = []

    def listen_on(*args: object, **_options: object) -> str:
        opened.append(args)
        return "port"

    monkeypatch.setattr(bl2.sys, "platform", "linux")
    monkeypatch.setattr(
        bl2.serial.tools.list_ports, "comports", lambda: listings.pop(0)
    )
    monkeypatch.setattr(bl2.serial, "Serial", listen_on)
    heard = bl2.listen(stale=frozenset({dead.device}))
    assert (heard.port, heard.after) == ("port", pytest.approx(0.3))
    assert opened == [("/dev/ttyACM1",)]


def test_listener_names_a_port_it_may_not_open_at_its_deadline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    denied_listener(monkeypatch, present=10**6)
    clock = iter([0, 1, 2, 46])
    monkeypatch.setattr(bl2.time, "monotonic", lambda: next(clock))
    with pytest.raises(bl2.PortDeniedError, match="/dev/ttyACM0"):
        bl2.listen()


def test_listener_names_a_port_it_may_not_open_once_the_window_closes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    looked = denied_listener(monkeypatch, present=3)
    with pytest.raises(bl2.PortDeniedError, match="/dev/ttyACM0"):
        bl2.listen()
    assert len(looked) == 4


def test_listener_opens_a_port_once_udev_lets_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    denied_listener(monkeypatch, opens=True, present=10**6)
    assert bl2.listen().port == "port"


def test_listener_takes_a_dead_port_s_name_again_once_that_port_has_gone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    back = types.SimpleNamespace(device="/dev/ttyACM0", pid=0x2000, vid=0x0E8D)
    listings: list[list[object]] = [[], [back]]
    opened: list[tuple[object, ...]] = []

    def listen_on(*args: object, **_options: object) -> str:
        opened.append(args)
        return "port"

    monkeypatch.setattr(bl2.sys, "platform", "linux")
    monkeypatch.setattr(
        bl2.serial.tools.list_ports, "comports", lambda: listings.pop(0)
    )
    monkeypatch.setattr(bl2.serial, "Serial", listen_on)
    assert bl2.listen(stale=frozenset({back.device})).port == "port"
    assert opened == [("/dev/ttyACM0",)]


def test_listener_times_a_port_present_at_its_first_look_from_its_own_start(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    port = types.SimpleNamespace(device="/dev/ttyACM0", pid=0x2000, vid=0x0E8D)
    monkeypatch.setattr(bl2.sys, "platform", "linux")
    monkeypatch.setattr(bl2.serial.tools.list_ports, "comports", lambda: [port])
    monkeypatch.setattr(bl2.serial, "Serial", lambda *_a, **_k: "port")
    assert bl2.listen().after == pytest.approx(0.2)


def test_mismatch_reports_expected_and_received_bytes() -> None:
    port = Port(IMAGE)
    port.reply[-9:] = b"\xff\xf3"
    with pytest.raises(
        FatalError, match=r"BL2 response mismatch \(expected 00 00, got ff f3\)"
    ):
        bl2.upload(port, IMAGE, window=True)
    assert b"\xd5" not in port.sent


def test_mismatch_shows_only_the_tail_of_a_long_reply(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(bl2, "until_read", lambda *_a, **_k: b"\x01" * 40 + b"\xff")
    with pytest.raises(FatalError, match=r"got \.\.\. (01 ){15}ff\)"):
        bl2.expect(Port(IMAGE), b"\x00", until=True)
    monkeypatch.setattr(bl2, "read", lambda *_a, **_k: b"")
    with pytest.raises(FatalError, match=r"got nothing\)"):
        bl2.expect(Port(IMAGE), b"\x00")


@pytest.mark.parametrize("short_at", [1, 5, 9])
def test_short_writes_abort(short_at: int | None) -> None:
    image = b"\xd0\x0d\xfe\xedabc"
    for window in (False, True):
        port = Port(image, short_at=short_at)
        with pytest.raises(FatalError, match="Short"):
            bl2.upload(port, image, window=window)
        assert b"\xd5" not in port.sent


def test_upload_checks_checksum_before_execution() -> None:
    port = Port(IMAGE)
    bl2.upload(port, IMAGE)
    assert port.sent[-2:] == [b"\xd5", b"\xff" * 4]
    assert b"".join(port.sent[8:-2]) == IMAGE
    assert not port.dtr
    assert port.rts
    port = Port(IMAGE, bad_checksum=True)
    with pytest.raises(FatalError, match="mismatch"):
        bl2.upload(port, IMAGE)
    assert b"\xd5" not in port.sent


def test_upload_takes_the_checksum_it_is_given_and_computes_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    port, refused, expected = Port(IMAGE), Port(IMAGE), bl2.checksum(IMAGE)
    computed: list[bytes] = []
    monkeypatch.setattr(bl2, "checksum", computed.append)
    bl2.upload(port, IMAGE, expected=expected)
    assert port.sent[-2:] == [b"\xd5", b"\xff" * 4]
    assert not computed
    with pytest.raises(FatalError, match="mismatch"):
        bl2.upload(refused, IMAGE, expected=b"xx")
    assert b"\xd5" not in refused.sent
