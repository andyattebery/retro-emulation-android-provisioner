from reap.config.merge import Layer, merge_layers


def test_maps_merge_and_scalars_replace():
    merged = merge_layers(
        [
            Layer(1, "built-in defaults", {
                "systems": {"nintendo_ds": {"enabled": False, "emulator": "melonds"}},
                "pack": {"variant": "standard"},
            }),
            Layer(3, 'built-in model profile "thor"', {
                "systems": {"nintendo_ds": {"emulator": "watermelonds"}},
                "pack": {"variant": "dual-screen"},
            }),
            Layer(4, "config.yaml top level", {"systems": {"nintendo_ds": {"enabled": True}}}),
        ]
    )
    assert merged.values == {
        "systems": {"nintendo_ds": {"enabled": True, "emulator": "watermelonds"}},
        "pack": {"variant": "dual-screen"},
    }
    assert merged.sources[("systems", "nintendo_ds", "enabled")] == "config.yaml top level"
    assert merged.sources[("systems", "nintendo_ds", "emulator")] == 'built-in model profile "thor"'
    assert merged.sources[("pack", "variant")] == 'built-in model profile "thor"'


def test_lists_are_replaced_whole():
    merged = merge_layers(
        [
            Layer(1, "a", {"chipsets": {"f": {"soc_models": ["A", "B"]}}}),
            Layer(4, "b", {"chipsets": {"f": {"soc_models": ["C"]}}}),
        ]
    )
    assert merged.values["chipsets"]["f"]["soc_models"] == ["C"]
    assert merged.sources[("chipsets", "f", "soc_models")] == "b"


def test_a_map_replacing_a_scalar_drops_the_old_source():
    merged = merge_layers([Layer(1, "a", {"x": 1}), Layer(4, "b", {"x": {"y": 2}})])
    assert merged.values == {"x": {"y": 2}}
    assert merged.sources == {("x", "y"): "b"}


def test_inputs_are_not_mutated():
    base = {"pack": {"variant": "standard"}, "chipsets": {"f": {"soc_models": ["A"]}}}
    merge_layers([Layer(1, "a", base), Layer(4, "b", {"pack": {"variant": "dual-screen"}})])
    assert base == {"pack": {"variant": "standard"}, "chipsets": {"f": {"soc_models": ["A"]}}}
