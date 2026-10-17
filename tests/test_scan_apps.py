from reap.scan.apps import SCANNERS


def test_every_scanner_states_what_it_doesnt_read():
    for name, module in SCANNERS.items():
        beyond = getattr(module, "BEYOND", None)
        assert isinstance(beyond, tuple) and beyond and all(isinstance(line, str) and line for line in beyond), name
