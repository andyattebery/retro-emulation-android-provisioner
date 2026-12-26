"""`reap config options` (docs/topics/cli.md#commands): a core's options, with no device and whatever config.yaml holds."""

import io
import os
import subprocess
import sys

from reap import cli
from reap.appdata import Apps, CoreOption
from reap.config.options import listing
from tests.fakes import FakeAdb
from tests.test_core_option_values import MGBA, SNES9X


def test_the_listing_gives_a_name_the_menus_words_the_choices_and_the_default():
    lines = listing("mix", {**SNES9X, **MGBA}).splitlines()
    assert lines[0].startswith("mix: 5 options, set under cores.mix.options, or systems.<system>.options")
    at = lines.index("snes9x_blend")
    assert lines[at + 1:at + 4] == ["  menu     Label", "  choices  disabled, merge, blur (Smoothed)", "  default  disabled"]
    at = lines.index("mgba_carts")
    assert lines[at + 2:at + 4] == ["  choices  any text: the core makes its list when it runs", "  default  none"]
    at = lines.index("snes9x_aspect")
    assert lines[at + 2:at + 4] == ["  choices  '4:3', auto, '8:7'", "  default  '4:3'"]


def test_an_option_whose_default_the_core_makes_says_so():
    lines = listing("neocd", {"neocd_bios": CoreOption("BIOS", None, (), open=True)}).splitlines()
    assert lines[-2:] == ["  choices  any text: the core makes its list when it runs", "  default  made when the core runs, as its choices are"]


def test_config_options_needs_no_device_and_no_good_config(tmp_path):
    (tmp_path / "config.yaml").write_text("cores: {gambatte: {options: {typo: x}}}\n", encoding="utf-8")
    out, err = io.StringIO(), io.StringIO()
    assert cli.main(["--workspace", str(tmp_path), "config", "options", "gambatte"], adb=FakeAdb([]), out=out, err=err) == 0
    assert set(Apps().core("gambatte").options) <= set(out.getvalue().splitlines())
    for core, why in (("gambate", "did you mean `gambatte`?"), ("myown", "reap has no facts of a core `myown`")):
        assert cli.main(["--workspace", str(tmp_path), "config", "options", core], adb=FakeAdb([]), out=out, err=err) == 1
        assert why in err.getvalue()


def test_a_character_the_terminals_code_page_lacks_stops_nothing():  # mGBA has an arrow in a choice; a pipe on Windows is cp1252
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    done = subprocess.run([sys.executable, "-m", "reap", "config", "options", "mgba"], env=env, capture_output=True)
    assert (done.returncode, done.stderr) == (0, b"") and b"mgba_skip_bios" in done.stdout
