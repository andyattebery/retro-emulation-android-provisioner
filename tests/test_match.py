from reap.config.match import chipset_family, match_tier, matches
from reap.device.facts import DeviceFacts

CHIPSETS = {
    "snapdragon_8_gen_2": {"description": "8 Gen 2", "soc_models": ["SM8550", "QCS8550", "SG8275"]},
    "snapdragon_865": {"description": "865", "soc_models": ["SM8250"]},
}


def facts(**overrides):
    values = dict(
        connection_id="T1", serial="S1", manufacturer="AYN", model="TestThor", codename="thor",
        soc_model="QCS8550", abis=("arm64-v8a",), sdk=34, gles_major=3,
    )
    values.update(overrides)
    return DeviceFacts(**values)


def test_family_lookup_ignores_case():
    assert chipset_family("qcs8550", CHIPSETS) == "snapdragon_8_gen_2"


def test_unknown_or_empty_soc_has_no_family():
    assert chipset_family("SM8650", CHIPSETS) is None
    assert chipset_family("", CHIPSETS) is None


def test_match_tier_is_the_most_specific_key():
    assert match_tier({"chipset": "snapdragon_8_gen_2"}) == "chipset"
    assert match_tier({"model": "TestThor"}) == "model"
    assert match_tier({"chipset": "snapdragon_8_gen_2", "model": "TestThor"}) == "model"
    assert match_tier({"model": "TestThor", "serial": "S1"}) == "serial"


def test_every_key_must_match():
    device = facts()
    assert matches({"model": "TestThor"}, device, "snapdragon_8_gen_2")
    assert matches({"model": "TestThor", "manufacturer": "AYN"}, device, "snapdragon_8_gen_2")
    assert not matches({"model": "TestThor", "manufacturer": "Retroid"}, device, "snapdragon_8_gen_2")
    assert matches({"model": "TestThor", "codename": "thor"}, device, "snapdragon_8_gen_2")
    assert not matches({"model": "TestThor", "codename": "other"}, device, "snapdragon_8_gen_2")
    assert matches({"chipset": "snapdragon_8_gen_2"}, device, "snapdragon_8_gen_2")
    assert not matches({"chipset": "snapdragon_8_gen_2"}, device, None)


def test_numeric_match_values_match():
    assert matches({"serial": 12345678}, facts(serial="12345678"), None)
