from reap.config.merge import Layer, merge_layers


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
    base = {"pack": {"version": "latest"}, "chipsets": {"f": {"soc_models": ["A"]}}}
    merge_layers([Layer(1, "a", base), Layer(4, "b", {"pack": {"version": "v8.0.1"}})])
    assert base == {"pack": {"version": "latest"}, "chipsets": {"f": {"soc_models": ["A"]}}}
