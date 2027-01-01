from __future__ import annotations

import dataclasses
import json
import sys
import zipfile
from typing import TYPE_CHECKING

import pytest
import update_checker

from firebreak import __main__ as main
from firebreak.devices import BISCUIT, BUILDS, DEFAULTS, DONUT, RADAR, TARGETS
from firebreak.devices.cupcake import CUPCAKE
from firebreak.run import identify

if TYPE_CHECKING:
    import pathlib

    from firebreak.plugin import Device


def ran(*, device: Device, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(name="build", target=main.ARGUMENTS, value="")
    monkeypatch.setattr(name="factory_reset", target=main.ARGUMENTS, value=False)
    monkeypatch.setattr(name="insecure_adb", target=main.ARGUMENTS, value=False)
    monkeypatch.setattr(name="target", target=main.ARGUMENTS, value="")
    monkeypatch.setattr(name="which", target=main.shutil, value=lambda **_: "adb")
    for name in ("check_adb", "check_python", "check_root", "make_cache"):
        monkeypatch.setattr(name=name, target=main, value=lambda: None)
    monkeypatch.setattr(
        name="choose_target",
        target=main,
        value=lambda *, name, **_: TARGETS[device][name or DEFAULTS.get(device)],
    )
    monkeypatch.setattr(name="bootrom_device", target=main, value=lambda: None)
    monkeypatch.setattr(name="root", target=main, value=lambda: sys.exit(0))
    monkeypatch.setattr(name="check_for_update", target=main, value=lambda: None)


def test_a_bare_run_prints_the_help_and_stops(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="argv", target=sys, value=["firebreak"])
    with pytest.raises(SystemExit, match="1"):
        main.parsed()
    said = capsys.readouterr().out
    assert said.startswith("usage: firebreak")
    assert "arguments have changed" not in said


def test_a_bootrom_build_is_held_in_its_bootrom_instead_of_fastboot(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    ran(device=BISCUIT, monkeypatch=monkeypatch)
    monkeypatch.setattr(name="fastboot", target=main.SESSION, value=True)
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "stock", "5.5.0.3"]
    )
    with pytest.raises(SystemExit):
        main.cli()
    assert main.SESSION.fastboot is True
    said = " ".join(capsys.readouterr().out.split())
    assert "cannot leave the Echo Dot (2nd Generation) in fastboot" in said
    assert "holds it in its bootrom" in said


def test_a_bootrom_names_the_device_before_the_target_is_chosen(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[Device | None] = []
    ran(device=RADAR, monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="choose_target",
        target=main,
        value=lambda *, device, name, **_: (
            asked.append(device),
            TARGETS[RADAR][name or DEFAULTS[RADAR]],
        )[1],
    )
    monkeypatch.setattr(name="bootrom_device", target=main, value=lambda: RADAR)
    monkeypatch.setattr(name="argv", target=sys, value=["firebreak", "unlock"])
    with pytest.raises(SystemExit):
        main.cli()
    assert asked == [RADAR]


def test_a_build_the_device_has_no_ota_for_is_refused(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran(device=RADAR, monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "stock", "5.5.0.3"]
    )
    with pytest.raises(
        main.FatalError,
        match=r"the Echo \(2nd Generation\) has no stock build 5\.5\.0\.3\."
        r" `firebreak builds` lists",
    ):
        main.cli()


def test_a_child_does_not_check_for_an_update(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "_child", "emos", "find", "any"]
    )
    monkeypatch.setattr(name="child_main", target=main, value=lambda **_: 0)
    monkeypatch.setattr(
        name="check_for_update", target=main, value=lambda: pytest.fail("checked")
    )
    with pytest.raises(SystemExit, match="0"):
        main.main()


@pytest.mark.parametrize(
    argnames=("arguments", "said"),
    argvalues=[
        (
            ["--device", "biscuit", "amonet-radar-v1.0.1"],
            "argument COMMAND: invalid choice",
        ),
        (["--device", "radar", "unlock", "fireos5"], "unlock takes no --device"),
        (["--device", "crown"], "argument --device: invalid choice"),
        (["--device", "radar", "stock", "5.5.0.3"], "stock takes no --device"),
        (["--device", "biscuit", "survey", "x"], "survey takes no --device"),
    ],
    ids=[
        "unknown-target",
        "unlock",
        "device-without-targets",
        "stock",
        "survey",
    ],
)
def test_a_device_is_one_with_targets_and_only_the_short_takes_one(
    *,
    arguments: list[str],
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    said: str,
) -> None:
    monkeypatch.setattr(name="argv", target=sys, value=["firebreak", *arguments])
    with pytest.raises(SystemExit):
        main.cli()
    assert said in capsys.readouterr().err


def test_a_failing_update_check_is_silent(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def failed(*_: object, **__: str) -> None:
        raise RuntimeError

    monkeypatch.setattr(name="check", target=update_checker.UpdateChecker, value=failed)
    main.check_for_update()
    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize(
    ("name", "version"),
    [
        ("update-kindle-biscuit_puffin-NS6575_user_8349_0013323246980.bin", "6.5.7.5"),
        ("update-kindle-biscuit_puffin-NS65751_user_8888_0013759592580.bin", "6575.1"),
        ("update-kindle-biscuit_puffin-NS65741_user_8146_0013222531716.bin", "6574.1"),
    ],
)
def test_a_fifth_codename_digit_names_a_patch_not_another_dot(
    *, name: str, version: str
) -> None:
    assert main.fireos_version(build="ignored", name=name) == version


@pytest.mark.parametrize(
    argnames=("arguments", "message"),
    argvalues=[
        (
            ["unlock", "fireos6", "--end-in-fireos"],
            "unrecognized arguments: --end-in-fireos",
        ),
        (["--end-in-fireos", "report"], "report takes no --end-in-fireos"),
        (["stock", "--no-wait"], "unrecognized arguments: --no-wait"),
        (["bootrom", "--device", "biscuit"], "bootrom takes no --device"),
        (["--device", "radar", "bootrom"], "bootrom takes no --device"),
        (["stock", "--device", "biscuit"], "stock takes no --device"),
        (["twrp", "--device", "radar"], "twrp takes no --device"),
        (["--insecure-adb", "stock"], "stock takes no --insecure-adb"),
        (
            ["--insecure-adb", "stock", "--device", "cannoli"],
            "stock takes no --insecure-adb",
        ),
        (["twrp", "--insecure-adb"], "unrecognized arguments: --insecure-adb"),
    ],
)
def test_a_flag_is_refused_on_a_command_that_does_not_take_it(
    *,
    arguments: list[str],
    capsys: pytest.CaptureFixture[str],
    message: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(name="argv", target=sys, value=["firebreak", *arguments])
    with pytest.raises(SystemExit):
        main.parsed()
    assert message in capsys.readouterr().err


@pytest.mark.parametrize(
    argnames=("arguments", "own"),
    argvalues=[
        (["stock"], (False, False, False)),
        (["unlock"], (False, False, False)),
        (["unlock", "--check"], (True, False, False)),
        (["unlock", "--select-b"], (False, False, True)),
    ],
    ids=["stock", "unlock", "check", "select-b"],
)
def test_a_laser_s_options_are_parsed_on_stock_as_on_unlock(
    *,
    arguments: list[str],
    monkeypatch: pytest.MonkeyPatch,
    own: tuple[bool, bool, bool],
) -> None:
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", *arguments, "--device", "laser"]
    )
    options = main.parsed()
    assert (options.check, options.select_a, options.select_b) == own


@pytest.mark.parametrize(
    argnames=("build", "wanted"),
    argvalues=[([], ""), (["8349"], "8349")],
    ids=["no-build", "8349"],
)
def test_a_laser_s_stock_run_is_dispatched_to_its_restore_and_never_to_the_rescue(
    *, build: list[str], monkeypatch: pytest.MonkeyPatch, wanted: str
) -> None:
    laser = main.DEVICES["laser"]
    ran(device=laser, monkeypatch=monkeypatch)
    restored: list[dict[str, object]] = []
    monkeypatch.setattr(
        name="stock_build",
        target=main,
        value=lambda **options: restored.append(options),
    )
    monkeypatch.setattr(
        name="rescue", target=main.laser, value=lambda **_: pytest.fail("rescued")
    )
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "stock", *build, "--device", "laser"],
    )
    with pytest.raises(SystemExit):
        main.cli()
    assert restored == [{"device": laser, "force": False, "wanted": wanted}]
    assert main.ARGUMENTS.target.device is laser


def test_a_loader_route_named_with_device_waits_for_no_echo_on_usb(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A stock Dot 5 shows nothing on USB: with --device cannoli the route is taken as
    # named, where waiting for the Echo to say which it is never ended
    cannoli = main.DEVICES["cannoli"]
    ran(device=cannoli, monkeypatch=monkeypatch)
    monkeypatch.setattr(name="choose_target", target=main, value=identify.choose_target)
    monkeypatch.setattr(
        name="named_device", target=identify, value=lambda: pytest.fail("waited")
    )
    # the target's own check names no Echo either: it asks USB for nothing
    monkeypatch.setattr(name="check_target", target=identify, value=lambda **_: None)
    monkeypatch.setattr(
        name="bootrom_device",
        target=main,
        value=lambda: pytest.fail("read the bootrom"),
    )
    for command in (["unlock"], ["stock"]):
        monkeypatch.setattr(
            name="argv",
            target=sys,
            value=["firebreak", *command, "--device", "cannoli"],
        )
        with pytest.raises(SystemExit):
            main.cli()
        assert main.ARGUMENTS.target.device is cannoli
    assert main.ARGUMENTS.target.name == "stock"
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "unlock", "fireos5", "--device", "cannoli"],
    )
    with pytest.raises(main.FatalError, match="no fireos5 target for the Echo Dot"):
        main.cli()


@pytest.mark.parametrize("device", ["brownie", "cannoli", "cheesecake", "laser"])
@pytest.mark.parametrize("kept", [[], ["--no-factory-reset"]])
def test_a_loader_unlock_erases_nothing_whatever_the_reset_flags(
    *, device: str, kept: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Upstream's unlock erases by default and asks before it does. A loader route keeps
    # the setup as it always did: it takes --no-factory-reset as its own flag, and asks
    # nothing about an erase
    ran(device=main.DEVICES[device], monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "unlock", "--device", device, *kept],
    )
    with pytest.raises(SystemExit):
        main.cli()
    assert main.ARGUMENTS.factory_reset is False
    assert main.ARGUMENTS.reset_rooted is False


def test_a_loader_unlock_takes_no_factory_reset(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran(device=main.DEVICES["cannoli"], monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "unlock", "--device", "cannoli", "--factory-reset"],
    )
    with pytest.raises(SystemExit):
        main.cli()
    assert main.ARGUMENTS.target == ""


@pytest.mark.parametrize(
    "name",
    ["amonet-biscuit-v1.1.0", "amonet-biscuit-v1.1.0-bboe", "amonet-biscuit-v2.0.0"],
)
def test_a_name_removed_in_1_0_is_refused(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    monkeypatch.setattr(name="argv", target=sys, value=["firebreak", name])
    with pytest.raises(SystemExit, match="2"):
        main.parsed()
    assert "argument COMMAND: invalid choice" in capsys.readouterr().err


@pytest.mark.parametrize("device", ["brownie", "cannoli", "cheesecake"])
def test_a_nand_route_s_check_reaches_its_rehearsal_and_never_the_rescue_or_a_root(
    *, device: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran(device=main.DEVICES[device], monkeypatch=monkeypatch)
    rehearsed: list[bool] = []
    monkeypatch.setattr(
        name="rehearse", target=main.cannoli, value=lambda: rehearsed.append(True)
    )
    monkeypatch.setattr(
        name="rescue", target=main.laser, value=lambda **_: pytest.fail("rescued")
    )
    monkeypatch.setattr(name="root", target=main, value=lambda: pytest.fail("rooted"))
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "unlock", "--device", device, "--check"],
    )
    main.cli()
    assert rehearsed == [True]


def test_a_newer_release_is_named_with_how_to_upgrade(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    newer = update_checker.UpdateResult(
        available="9.0.0",
        package="gamer-firebreak",
        release_date=None,
        running=main.__version__,
    )
    monkeypatch.setattr(
        name="check", target=update_checker.UpdateChecker, value=lambda *_, **__: newer
    )
    command = "/a/very/long/path/to/a/virtual/environment/bin/python3 -m pip install"
    monkeypatch.setattr(name="upgrade", target=main, value=lambda: ("run", command))
    main.check_for_update()
    out, err = capsys.readouterr()
    *notice, line = out.splitlines()
    assert " ".join(" ".join(notice).split()) == (
        f"Version {main.__version__} of gamer-firebreak is outdated. Version"
        " 9.0.0 is available. To use it, run:"
    )
    assert line == "  " + command
    assert err == ""


def test_a_refused_user_stops_before_the_update_check(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="argv", target=sys, value=["firebreak"])
    monkeypatch.setattr(name="which", target=main.shutil, value=lambda **_: "adb")
    monkeypatch.setattr(name="check_root", target=main, value=lambda: sys.exit(1))
    monkeypatch.setattr(
        name="check_for_update", target=main, value=lambda: pytest.fail("checked")
    )
    with pytest.raises(SystemExit):
        main.cli()


@pytest.mark.parametrize(
    ("arguments", "fastboot"), [([], True), (["--end-in-fireos"], False)]
)
def test_a_restore_ends_in_fastboot_unless_asked_for_fire_os(
    *, arguments: list[str], fastboot: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran(device=BISCUIT, monkeypatch=monkeypatch)
    monkeypatch.setattr(name="fastboot", target=main.SESSION, value=not fastboot)
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "stock", "8344", *arguments]
    )
    with pytest.raises(SystemExit):
        main.cli()
    assert main.SESSION.fastboot is fastboot


def test_a_run_checks_for_an_update_once(*, monkeypatch: pytest.MonkeyPatch) -> None:
    checked: list[dict[str, str]] = []
    monkeypatch.setattr(name="argv", target=sys, value=["firebreak", "unlock"])
    monkeypatch.setattr(name="which", target=main.shutil, value=lambda **_: "adb")
    monkeypatch.setattr(name="check_root", target=main, value=lambda: None)
    monkeypatch.setattr(name="check_adb", target=main, value=lambda: sys.exit(1))
    monkeypatch.setattr(
        name="check",
        target=update_checker.UpdateChecker,
        value=lambda _, **options: checked.append(options),
    )
    with pytest.raises(SystemExit):
        main.cli()
    assert checked == [
        {"package_name": "gamer-firebreak", "package_version": main.__version__}
    ]


@pytest.mark.parametrize(
    ("raised", "said"),
    [
        (main.FatalError(message="no download link"), "ERROR: no download link"),
        (KeyboardInterrupt(), "stopped"),
        (
            main.subprocess.TimeoutExpired(cmd=["adb", "get-state"], timeout=30),
            "ERROR: adb get-state did not finish in 30 seconds",
        ),
    ],
)
def test_a_run_that_stops_exits_with_what_it_says(
    *, monkeypatch: pytest.MonkeyPatch, raised: BaseException, said: str
) -> None:
    def cli() -> None:
        raise raised

    monkeypatch.setattr(name="argv", target=sys, value=["firebreak"])
    monkeypatch.setattr(name="cli", target=main, value=cli)
    with pytest.raises(SystemExit) as stopped:
        main.main()
    assert str(stopped.value) == said


def test_a_run_with_no_update_check_does_not_check(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "--no-update-check"]
    )
    monkeypatch.setattr(name="which", target=main.shutil, value=lambda **_: "adb")
    monkeypatch.setattr(name="check_root", target=main, value=lambda: None)
    monkeypatch.setattr(name="check_adb", target=main, value=lambda: sys.exit(1))
    monkeypatch.setattr(
        name="check_for_update", target=main, value=lambda: pytest.fail("checked")
    )
    with pytest.raises(SystemExit):
        main.cli()


def test_a_target_only_one_device_has_reads_no_bootrom(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran(device=BISCUIT, monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="TARGETS", target=identify, value={BISCUIT: TARGETS[BISCUIT]}
    )
    monkeypatch.setattr(
        name="bootrom_device", target=main, value=lambda: pytest.fail("read")
    )
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "unlock", "fireos5"]
    )
    with pytest.raises(SystemExit):
        main.cli()


def test_an_empty_build_to_unlock_to_is_refused(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "unlock", "--to", "", "--force"]
    )
    with pytest.raises(SystemExit):
        main.parsed()
    assert "BUILD is empty" in capsys.readouterr().err


def test_an_option_before_a_command_that_does_not_take_it_is_refused(
    *,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "--force", "report"]
    )
    with pytest.raises(SystemExit):
        main.parsed()
    assert "report takes no --force" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("options", "reset", "rooted"),
    [
        ([], True, False),
        (["--factory-reset"], True, True),
        (["--no-factory-reset"], False, False),
    ],
    ids=["default", "factory-reset", "no-factory-reset"],
)
@pytest.mark.parametrize("device", [BISCUIT, RADAR], ids=["biscuit", "radar"])
def test_an_unlock_resets_unless_told_not_to(
    *,
    device: Device,
    monkeypatch: pytest.MonkeyPatch,
    options: list[str],
    reset: bool,
    rooted: bool,
) -> None:
    ran(device=device, monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "unlock", "fireos6", *options]
    )
    with pytest.raises(SystemExit):
        main.cli()
    assert main.ARGUMENTS.factory_reset is reset
    assert main.ARGUMENTS.reset_rooted is rooted


@pytest.mark.parametrize(
    "arguments",
    [
        ["unlock", "--device", "cupcake"],
        ["--device", "donut", "stock"],
        ["bootrom", "--device", "donut"],
        ["twrp", "--device", "cupcake"],
    ],
)
def test_every_command_takes_a_device_whose_bootrom_another_shares(
    *, arguments: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="argv", target=sys, value=["firebreak", *arguments])
    assert main.parsed().device in {"cupcake", "donut"}


@pytest.mark.parametrize("device", ["brownie", "cannoli"])
def test_insecure_adb_reaches_a_loader_unlock(
    *, device: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran(device=main.DEVICES[device], monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "unlock", "--device", device, "--insecure-adb"],
    )
    with pytest.raises(SystemExit):
        main.cli()
    assert main.ARGUMENTS.insecure_adb is True
    assert main.ARGUMENTS.target.device is main.DEVICES[device]


@pytest.mark.parametrize(
    "arguments",
    [["unlock", "fireos6", "--insecure-adb"], ["--insecure-adb", "unlock"]],
)
def test_insecure_adb_reaches_an_unlock(
    *, arguments: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    ran(device=BISCUIT, monkeypatch=monkeypatch)
    monkeypatch.setattr(name="argv", target=sys, value=["firebreak", *arguments])
    with pytest.raises(SystemExit):
        main.cli()
    assert main.ARGUMENTS.insecure_adb is True


@pytest.mark.parametrize(
    argnames=("arguments", "rescued"),
    argvalues=[
        (["--check"], {"check": True, "force": False, "select": "a", "serial": None}),
        (
            ["--select-a"],
            {"check": False, "force": False, "select": "a", "serial": None},
        ),
        (
            ["--force", "--serial", "TEST1234", "--select-b"],
            {"check": False, "force": True, "select": "b", "serial": "TEST1234"},
        ),
    ],
    ids=["check", "select-a", "select-b"],
)
def test_laser_s_check_and_selection_reach_the_rescue(
    *,
    arguments: list[str],
    monkeypatch: pytest.MonkeyPatch,
    rescued: dict[str, object],
) -> None:
    ran(device=main.DEVICES["laser"], monkeypatch=monkeypatch)
    asked: list[dict[str, object]] = []
    monkeypatch.setattr(
        name="rescue", target=main.laser, value=lambda **options: asked.append(options)
    )
    monkeypatch.setattr(name="root", target=main, value=lambda: pytest.fail("rooted"))
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "unlock", "--device", "laser", *arguments],
    )
    main.cli()
    assert asked == [rescued]


def test_no_newer_release_says_nothing(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        name="check", target=update_checker.UpdateChecker, value=lambda *_, **__: None
    )
    main.check_for_update()
    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize(
    ("command", "named", "answer"), [("short", DONUT, None), ("twrp", None, DONUT)]
)
def test_only_short_is_named_by_its_device(
    *,
    answer: Device | None,
    command: str,
    monkeypatch: pytest.MonkeyPatch,
    named: Device | None,
) -> None:
    monkeypatch.setattr(name="device", target=main.SESSION, value=None)
    monkeypatch.setattr(name="bootrom_answer", target=main.SESSION, value=None)
    main.given_device(command=command, name="donut")
    assert main.SESSION.device is named
    assert main.SESSION.bootrom_answer is answer


@pytest.mark.parametrize(
    argnames=("arguments", "parsed"),
    argvalues=[
        (["--force", "bootrom"], ("bootrom", "", True, None, False)),
        (["bootrom", "--force"], ("bootrom", "", True, None, False)),
        (
            ["--device", "biscuit", "short"],
            ("short", "", False, "biscuit", False),
        ),
        (
            ["short", "--device", "biscuit"],
            ("short", "", False, "biscuit", False),
        ),
        (
            ["--verbose", "unlock", "fireos6"],
            ("unlock", "", False, None, True),
        ),
        (
            ["unlock", "fireos6", "--verbose"],
            ("unlock", "", False, None, True),
        ),
        (["--verbose", "write-test"], ("write-test", "", False, None, True)),
        (["write-test", "--verbose"], ("write-test", "", False, None, True)),
        (["report", "--verbose"], ("report", "", False, None, True)),
    ],
)
def test_options_count_before_or_after_the_target_or_command(
    *,
    arguments: list[str],
    monkeypatch: pytest.MonkeyPatch,
    parsed: tuple[object, ...],
) -> None:
    monkeypatch.setattr(name="argv", target=sys, value=["firebreak", *arguments])
    options = main.parsed()
    assert (
        options.command,
        options.build,
        options.force,
        options.device,
        options.verbose,
    ) == parsed


def test_ordered_puts_a_rebuild_after_its_version() -> None:
    assert main.ordered(builds=["5.5.0.3", "8149", "5.5.0.3-1973", "5.5.3.1"]) == [
        "8149",
        "5.5.3.1",
        "5.5.0.3-1973",
        "5.5.0.3",
    ]


def test_reset_is_refused_on_a_command_that_installs_no_fire_os_6(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "--factory-reset", "stock"]
    )
    with pytest.raises(SystemExit):
        main.cli()
    assert "stock takes no --factory-reset" in capsys.readouterr().err
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "stock", "--factory-reset"]
    )
    with pytest.raises(SystemExit):
        main.cli()
    assert "unrecognized arguments: --factory-reset" in capsys.readouterr().err


def test_reset_is_refused_on_a_target_that_installs_no_fire_os_6(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran(device=BISCUIT, monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "unlock", "fireos5", "--no-factory-reset"],
    )
    with pytest.raises(main.FatalError, match="fireos5 takes no --no-factory-reset"):
        main.cli()


def test_stock_asks_before_a_build_not_verified(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[tuple[bool, str, str]] = []
    monkeypatch.setattr(
        name="confirm",
        target=main,
        value=lambda *, force, question, what: asked.append((force, question, what)),
    )
    monkeypatch.setitem(
        BUILDS[RADAR],
        "8338",
        dataclasses.replace(BUILDS[RADAR]["8338"], verified=False),
    )
    main.stock_build(device=RADAR, force=False, wanted="8149")
    assert not asked
    main.stock_build(device=RADAR, force=True, wanted="8338")
    assert asked == [
        (
            True,
            "Restore stock 8338 anyway?",
            (
                "stock 8338 is not yet verified on hardware for the Echo (2nd"
                " Generation), so firebreak asks before it restores it"
            ),
        )
    ]


def test_stock_asks_before_a_cheesecake_s_8349_and_not_before_its_8888(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[tuple[bool, str, str]] = []
    monkeypatch.setattr(
        name="confirm",
        target=main,
        value=lambda *, force, question, what: asked.append((force, question, what)),
    )
    cheesecake = main.DEVICES["cheesecake"]
    main.stock_build(device=cheesecake, force=False, wanted="8888")
    assert not asked
    main.stock_build(device=cheesecake, force=True, wanted="8349")
    assert asked == [
        (
            True,
            "Restore stock 8349 anyway?",
            (
                "stock 8349 is not yet verified on hardware for the Echo Dot with"
                " Clock (5th Generation), so firebreak asks before it restores it"
            ),
        )
    ]


def test_stock_asks_before_cannoli_s_8888_which_no_dot_has_run(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[str] = []
    ran(device=main.DEVICES["cannoli"], monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="confirm", target=main, value=lambda *, what, **_: asked.append(what)
    )
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "stock", "8888", "--device", "cannoli"],
    )
    with pytest.raises(SystemExit):
        main.cli()
    assert main.ARGUMENTS.build == "8888"
    assert asked == [
        (
            "stock 8888 is not yet verified on hardware for the Echo Dot (5th"
            " Generation), so firebreak asks before it restores it"
        )
    ]


def test_stock_asks_not_before_a_laser_s_8349(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[tuple[bool, str, str]] = []
    monkeypatch.setattr(
        name="confirm",
        target=main,
        value=lambda *, force, question, what: asked.append((force, question, what)),
    )
    main.stock_build(device=main.DEVICES["laser"], force=False, wanted="8349")
    assert not asked


@pytest.mark.parametrize("build", [[], ["8338"]])
def test_stock_takes_end_in_fireos(
    *, build: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "stock", *build, "--end-in-fireos"]
    )
    assert main.parsed().end_in_fireos is True


def test_stock_takes_force(*, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "stock", "4405", "--force"]
    )
    assert main.parsed().force is True


@pytest.mark.parametrize(
    argnames=("arguments", "device", "build"),
    argvalues=[
        (["stock"], BISCUIT, "8888"),
        (["stock", "4315"], BISCUIT, "4315"),
        (["unlock", "fireos6"], BISCUIT, ""),
        (["stock"], RADAR, "8888"),
    ],
    ids=["stock-alone", "stock-with-a-build", "another-target", "radar-stock"],
)
def test_the_build_each_target_gets(
    *,
    arguments: list[str],
    build: str,
    device: Device,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ran(device=device, monkeypatch=monkeypatch)
    monkeypatch.setattr(name="argv", target=sys, value=["firebreak", *arguments])
    with pytest.raises(SystemExit):
        main.cli()
    assert main.ARGUMENTS.build == build


def test_the_builds_list_gives_each_device_a_block_newest_first() -> None:
    blocks = main.builds_list().split("\n\n")
    assert [block.partition("\n")[0] for block in blocks] == [
        "Echo Dot (2nd Generation), 8888 when left out:",
        "Echo Dot (4th Generation), 8349 when left out:",
        "Echo Dot (5th Generation), 8349 when left out:",
        "Echo Dot with Clock (5th Generation), 8888 when left out:",
        "Echo Show 5 (2nd Generation), 8892 when left out:",
        "Echo Input, 8888 when left out:",
        "Echo Dot (3rd Generation), 8888 when left out:",
        "Amazon Echo (4th Generation), 8349 when left out:",
        "Echo (2nd Generation), 8888 when left out:",
        "Echo Spot (1st Generation), 5.5.6.9-9181 when left out:",
        "Echo Link, 5411 when left out:",
    ]
    # Every build ftvdb lists, newest first, each but 8349 as not yet restored to and
    # unlocked from on an Echo
    assert blocks[1].split("\n")[1:] == [
        "  8888          Fire OS 6575.1, not yet verified on hardware",
        "  8349          Fire OS 6.5.7.5",
        "  8344          Fire OS 6.5.7.5, not yet verified on hardware",
        "  8338          Fire OS 6.5.7.5, not yet verified on hardware",
        "  8149          Fire OS 6574.1, not yet verified on hardware",
        "  6562          Fire OS 6.5.7.3, not yet verified on hardware",
    ]
    # On a Dot
    assert blocks[2].split("\n")[1:] == [
        "  8888          Fire OS 6575.1, not yet verified on hardware",
        "  8349          Fire OS 6.5.7.5",
        "  8344          Fire OS 6.5.7.5, not yet verified on hardware",
        "  8338          Fire OS 6.5.7.5, not yet verified on hardware",
        "  8149          Fire OS 6574.1, not yet verified on hardware",
        "  7577          Fire OS 6.5.7.3, not yet verified on hardware",
        "  6562          Fire OS 6.5.7.3, not yet verified on hardware",
        "  4936          Fire OS 6.5.6.1, not yet verified on hardware",
    ]
    # 8888 alone of Cheesecake's six is marked verified: `stock` put it back on one and
    # an unlock rooted it there, reported on 2026-12-17, and rooted it on two more since
    assert blocks[3].split("\n")[1:] == [
        "  8888          Fire OS 6575.1",
        "  8349          Fire OS 6.5.7.5, not yet verified on hardware",
        "  8344          Fire OS 6.5.7.5, not yet verified on hardware",
        "  8338          Fire OS 6.5.7.5, not yet verified on hardware",
        "  8149          Fire OS 6574.1, not yet verified on hardware",
        "  6562          Fire OS 6.5.7.3, not yet verified on hardware",
    ]
    donut = blocks[6].split("\n")[1:]
    assert donut[0] == "  8888          Fire OS 6575.1"
    assert donut[-1] == "  1895          Fire OS 6.5.2.9"
    # Laser's one build is marked verified: `stock` has put it back whole on four
    # Lasers and its route has rooted it on eight
    assert blocks[7].split("\n")[1:] == [
        "  8349          Fire OS 6.5.7.5",
    ]


def test_the_builds_list_marks_a_build_not_verified(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(
        BUILDS[RADAR],
        "8338",
        dataclasses.replace(BUILDS[RADAR]["8338"], verified=False),
    )
    assert (
        "  8338          Fire OS 6.5.7.5, not yet verified on hardware"
        in main.builds_list()
    )


def test_the_help_lists_each_device_s_targets_its_default_first() -> None:
    lines = main.target_help().splitlines()
    assert lines[0] == "commands for the Echo Dot (2nd Generation):"
    assert lines.index("  stock [BUILD]") < lines.index(
        "  unlock [TARGET], where TARGET is one of:"
    )
    assert lines[lines.index("  unlock [TARGET], where TARGET is one of:") + 1] == (
        "    fireos6, the default"
    )


def test_the_stock_help_names_each_default_and_the_builds_command() -> None:
    text = " ".join(main.stock_builds_help().split())
    assert "8888 on the Echo Dot (2nd Generation)" in text
    assert "8888 on the Echo (2nd Generation)" in text
    assert "8888 on the Echo Dot (3rd Generation)" in text
    assert "`firebreak builds` lists every build" in text


def test_the_two_reset_flags_exclude_each_other(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "unlock", "--factory-reset", "--no-factory-reset"],
    )
    with pytest.raises(SystemExit):
        main.parsed()
    assert "exclude each other" in capsys.readouterr().err


def test_to_a_build_not_verified_on_a_loader_device_is_asked_about_before_the_write(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Not as the command starts, as on the eMMC Echoes, where a terminal is needed:
    # there a Dot on 8888 already would be asked about a write that never comes. The
    # root stage asks, in TWRP, before slot A is written
    ran(device=main.DEVICES["cannoli"], monkeypatch=monkeypatch)
    monkeypatch.setattr(name="isatty", target=sys.stdin, value=lambda: False)
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "unlock", "--device", "cannoli", "--to", "8888"],
    )
    with pytest.raises(SystemExit):
        main.cli()
    assert main.ARGUMENTS.exact is True
    assert main.ARGUMENTS.target.installs.build == "8888"
    assert "8888 anyway" not in capsys.readouterr().out


@pytest.mark.parametrize("build", ["4936", "6562", "7577"])
def test_to_a_build_the_loader_device_cannot_root_stops_before_anything(
    *, build: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Cannoli lists 4936, 6562 and 7577, which ship other firmware than its loaders are
    # made for. --to takes what a layer may name, and these are refused as a layer's is
    ran(device=main.DEVICES["cannoli"], monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "unlock", "--device", "cannoli", "--to", build, "--force"],
    )
    with pytest.raises(
        main.FatalError, match=f"Fire OS 6 {build} on the Echo Dot \\(5th Generation\\)"
    ) as stopped:
        main.cli()
    assert "ships other firmware than the loaders are made for" in stopped.value.message
    assert "--to takes 8149, 8338, 8344, 8349, and 8888" in stopped.value.message


def test_to_a_build_the_loader_device_does_not_list_stops_before_anything(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Laser's table pins 8349 alone
    ran(device=main.DEVICES["laser"], monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "unlock", "--device", "laser", "--to", "8888", "--force"],
    )
    with pytest.raises(main.FatalError, match="no Fire OS 6 build 8888"):
        main.cli()


@pytest.mark.parametrize(
    ("build", "force", "asks"),
    [("5411", False, True), ("5411", True, False), ("8888", False, False)],
)
def test_to_asks_before_a_build_not_verified_on_the_echo(
    *, asks: bool, build: str, force: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran(device=CUPCAKE, monkeypatch=monkeypatch)
    monkeypatch.setattr(name="isatty", target=sys.stdin, value=lambda: False)
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "unlock", "--to", build, *(["--force"] if force else [])],
    )
    with pytest.raises(main.FatalError if asks else SystemExit) as stopped:
        main.cli()
    if asks:
        assert "build 5411 has not been unlocked onto" in str(stopped.value)
    else:
        assert main.ARGUMENTS.target.installs.build == build


@pytest.mark.parametrize(
    ("to", "refused"), [("", False), ("8349", False), ("8888", True)]
)
def test_to_beside_a_layer_names_one_build_or_the_run_stops(
    *,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    refused: bool,
    tmp_path: pathlib.Path,
    to: str,
) -> None:
    # A layer made for 8349 goes on alone or with --to 8349. --to 8888 beside it names
    # two builds, and the run stops before the Echo is touched, as the layers are read
    # when the command line is
    zipped = tmp_path / "port.zip"
    with zipfile.ZipFile(zipped, "w") as archive:
        archive.writestr(
            "overlay.json",
            json.dumps({
                "build": "8349",
                "files": [],
                "format": 1,
                "imports": [],
                "name": "port",
                "policy": [],
                "version": "1",
            }),
        )
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=[
            "firebreak",
            "unlock",
            "--device",
            "cannoli",
            *(["--to", to] if to else []),
            "--overlay",
            str(zipped),
        ],
    )
    if not refused:
        assert main.parsed().overlay == [zipped]
        return
    with pytest.raises(SystemExit):
        main.parsed()
    assert (
        "--to 8888 and a layer made for Fire OS 6 8349 name two builds"
        in capsys.readouterr().err
    )


@pytest.mark.parametrize(
    "given",
    [
        ["--device", "cannoli", "--check"],
        ["--device", "laser", "--check"],
        ["--device", "laser", "--select-a"],
        ["--device", "laser", "--select-b"],
    ],
)
def test_to_beside_an_option_that_goes_through_the_loader_alone_is_refused(
    *,
    capsys: pytest.CaptureFixture[str],
    given: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Each of the three goes through the USB loader alone and puts no build on, so --to
    # would name a build for a run that never puts one on: refused as the command line
    # is read, not dropped
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "unlock", *given, "--to", "8888"]
    )
    with pytest.raises(SystemExit, match="2"):
        main.parsed()
    assert "take no --to: each goes through the USB loader alone" in (
        capsys.readouterr().err
    )


def test_to_installs_its_build_exactly(*, monkeypatch: pytest.MonkeyPatch) -> None:
    ran(device=DONUT, monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="argv", target=sys, value=["firebreak", "unlock", "--to", "8138"]
    )
    with pytest.raises(SystemExit):
        main.cli()
    assert main.ARGUMENTS.target.installs.build == "8138"
    assert main.ARGUMENTS.target.name == "fireos6"
    assert main.ARGUMENTS.exact is True
    assert main.ARGUMENTS.factory_reset is True
    assert TARGETS[DONUT]["fireos6"].installs.build != "8138"


@pytest.mark.parametrize(
    ("argv", "match"),
    [
        (["unlock", "fireos5", "--to", "8138"], "fireos5 takes no --to"),
        (["unlock", "--to", "5.5.5.4"], "no Fire OS 6 build 5.5.5.4"),
        (["unlock", "--to", "1"], "no Fire OS 6 build 1"),
    ],
    ids=["fire-os-5-target", "fire-os-5-build", "unknown-build"],
)
def test_to_is_refused_where_no_fire_os_6_build_fits(
    *, argv: list[str], match: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran(device=BISCUIT, monkeypatch=monkeypatch)
    monkeypatch.setattr(name="argv", target=sys, value=["firebreak", *argv])
    with pytest.raises(main.FatalError, match=match):
        main.cli()


@pytest.mark.parametrize("device", ["brownie", "cannoli", "cheesecake", "laser"])
def test_to_names_the_build_a_loader_unlock_roots(
    *, device: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    # --to 8349 roots 8349 exactly, as on upstream's Echos, and erases nothing
    ran(device=main.DEVICES[device], monkeypatch=monkeypatch)
    monkeypatch.setattr(name="isatty", target=sys.stdin, value=lambda: False)
    monkeypatch.setattr(
        name="argv",
        target=sys,
        value=["firebreak", "unlock", "--device", device, "--to", "8349", "--force"],
    )
    with pytest.raises(SystemExit):
        main.cli()
    assert main.ARGUMENTS.target.device is main.DEVICES[device]
    assert main.ARGUMENTS.target.installs.build == "8349"
    assert main.ARGUMENTS.exact is True
    assert main.ARGUMENTS.factory_reset is False
