from reap.scan.release import highest_tag

PATTERN = r"v(\d+)\.(\d+)(?:\.(\d+))?"


class Tags:
    """A cache whose tags are the names given; each commit is `<name>-commit`."""

    def __init__(self, names):
        self.names = names

    def tags(self, url):
        return {name: f"{name}-commit" for name in self.names}


def test_a_missing_third_number_counts_as_zero():
    release = highest_tag(Tags(["v1.20", "v1.20.4", "v1.19", "v1.5.4-1041-ga16a7f0"]), "https://example.invalid/app.git", PATTERN)
    assert (release.name, release.ref, release.commit) == ("v1.20.4", "refs/tags/v1.20.4", "v1.20.4-commit")


def test_a_two_part_tag_above_every_three_part_one_wins():
    assert highest_tag(Tags(["v1.20.4", "v1.21"]), "https://example.invalid/app.git", PATTERN).name == "v1.21"
