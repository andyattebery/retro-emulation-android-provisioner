"""The rules that work a derived value out (docs/topics/settings.md#values-reap-works-out), on made-up sizes."""

import pytest

from reap.appdata import RULES, CoreFrame, CoreOption, CoreSource, Native, Screen, StoredCore
from reap.settings.rules import HANDLERS, Derived, Fit, core_fit, work_out


def screen(width, height):
    return Screen("Built-in Screen", (width, height), (height, width), (60,))


WIDE, SQUARE = screen(1920, 1080), screen(1240, 1080)
FOUR_THIRDS = Native((256, 224), 4 / 3)


def test_every_rule_has_a_handler():
    assert set(HANDLERS) == set(RULES)


def integer(size, on=WIDE, share=0.93, aspect=None):
    values = {"display.integer_scale_share": share, **({"display.aspect": aspect} if aspect else {})}
    return work_out("integer_fit", Fit(on, size), values)


def test_whole_steps_are_on_where_the_largest_that_fits_reaches_the_share():
    assert integer(Native((160, 144), 10 / 9)) == Derived(True, "7x is 93.3% of the screen")
    assert integer(FOUR_THIRDS) == Derived(False, "4x is 83.0% of the screen")
    assert integer(FOUR_THIRDS, share=0.8).value is True and integer(FOUR_THIRDS, share=0).value is True
    assert integer(Native((320, 240), 4 / 3), on=screen(1280, 960), share=1) == Derived(True, "4x is 100.0% of the screen")


def test_the_width_may_be_what_stops_the_next_step():
    game = Native((160, 144), 4 / 3)  # 192 wide as shown: 6.46 times across, 7.5 down
    assert integer(game, on=SQUARE) == Derived(False, "6x is 92.9% of the screen")


def test_the_shape_is_the_one_in_effect_and_never_whole_when_stretched():
    assert integer(FOUR_THIRDS, on=screen(1280, 960)).why == "4x is 93.4% of the screen"
    assert integer(FOUR_THIRDS, on=screen(1280, 960), aspect="16:9").why == "3x is 93.3% of the screen"  # 398 wide
    assert integer(Native((320, 240), 4 / 3), on=screen(1280, 960), aspect="stretch") == Derived(False)


def test_a_frame_larger_than_the_screen_fills_it():
    assert integer(Native((1024, 768), 4 / 3), on=screen(640, 480), share=0).value is False


def test_an_app_that_runs_many_systems_gets_no_answer_for_all_of_them():
    values = {"display.integer_scale_share": 0.93}
    assert work_out("integer_fit", Fit(WIDE), values) == Derived(None)
    assert work_out("integer_fit", Fit(WIDE), {**values, "display.integer_scale_share": 0}) == Derived(None)


@pytest.mark.parametrize("fit", [Fit(WIDE, per_game=True), Fit(WIDE, missing="its size isn't known")])
def test_a_system_with_no_one_size_is_whole_only_where_the_share_asks_for_it_always(fit):
    def answer(share, **more):
        return work_out("integer_fit", fit, {"display.integer_scale_share": share, **more})

    assert answer(0.01).value is False and answer(0).value is True
    assert answer(0, **{"display.aspect": "stretch"}).value is False


def resolution(size, on=WIDE, target=1.0, most=8):
    return work_out("resolution_fit", Fit(on, size), {"display.resolution_target": target, "display.resolution_scale_max": most})


def test_the_scale_is_the_smallest_that_reaches_the_target_up_to_the_ceiling():
    psp = Native((480, 272), 480 / 272)
    assert resolution(psp) == Derived(4, "4 reaches 1.0 of 1080 lines")
    assert resolution(psp, target=0.95, most=2) == Derived(2, "4 reaches 0.95 of 1080 lines; ceiling 2")
    assert resolution(Native((640, 540), 4 / 3)) == Derived(2, "2 reaches 1.0 of 1080 lines")  # met exactly
    assert resolution(Native((640, 1200), 4 / 3), target=0.5).value == 1  # never less than the app's own


def test_a_picture_wider_than_the_screen_is_measured_by_the_height_it_is_shown_at():
    assert resolution(Native((480, 272), 16 / 9), on=screen(1280, 960)) == Derived(3, "3 reaches 1.0 of 720 lines")


@pytest.mark.parametrize("rule", RULES)
def test_nothing_is_worked_out_without_a_screen(rule):
    assert work_out(rule, Fit(None, FOUR_THIRDS), {}) == Derived(None)


def test_an_app_with_no_one_size_gets_no_scale():
    assert resolution(None) == Derived(None)


def of_scales(scales, on=WIDE, target=1.0, most=8):
    """A core of 240 lines at 1x, with these scales."""
    fit = Fit(on, Native((320, 240), 4 / 3), scales=scales)
    return work_out("resolution_fit", fit, {"display.resolution_target": target, "display.resolution_scale_max": most})


def test_a_cores_scale_is_one_it_has():
    every = (1, 2, 3, 4, 5, 6, 7, 8)
    assert of_scales(every) == Derived(5, "5 reaches 1.0 of 1080 lines")
    assert of_scales(every, most=3) == Derived(3, "5 reaches 1.0 of 1080 lines; ceiling 3")
    assert of_scales((1, 2)) == of_scales((1, 2), most=3) == Derived(2, "5 reaches 1.0 of 1080 lines; it goes up to 2")
    assert of_scales((1, 2), most=2) == Derived(2, "5 reaches 1.0 of 1080 lines; ceiling 2")
    assert of_scales((1, 2, 4), target=0.6) == Derived(4, "3 reaches 0.6 of 1080 lines; the next it has is 4")
    assert of_scales((1, 2, 4), target=0.6, most=3) == Derived(2, "3 reaches 0.6 of 1080 lines; ceiling 3")
    assert of_scales((2, 4), most=1) == Derived(None)


def test_a_cores_1x_size_is_its_frame_over_the_scale_it_starts_at():
    option = CoreOption("Size", "2x", (("1x", None), ("2x", None)))

    def fit(**native):
        stored = StoredCore("a", CoreSource("u", "b", "c"), "A", {name: CoreFrame(size, {"size": "2x"}) for name, size in native.items()}, {"size": option})
        return core_fit(WIDE, stored, "size", {"1x": 1, "2x": 2})

    double, other = Native((640, 480), 4 / 3), Native((512, 480), 4 / 3)
    assert fit(gb=double, gbc=double) == Fit(WIDE, Native((320, 240), 4 / 3), scales=(1, 2))
    assert fit(gb=double, gbc=other).native is None is fit(gb=None).native  # no one size between them
