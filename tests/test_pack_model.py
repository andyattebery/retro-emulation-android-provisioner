import json

from reap.pack.model import Pack, entry_from_source, parse_entry, parse_pack
from reap.pack.settings import refusal_reasons


def raw_entry(**settings):
    base = {"sortMethodChoice": "date", "fallbackToOlderReleases": True, "apkFilterRegEx": ""}
    base.update(settings)
    return {
        "id": "org.example.app", "url": "https://github.com/o/r", "author": "o", "name": "App",
        "preferredApkIndex": 0, "additionalSettings": json.dumps(base), "categories": ["Emulator"],
        "overrideSource": "GitHub", "allowIdChange": False,
    }


def test_parse_entry_decodes_the_settings_string():
    entry = parse_entry(raw_entry(apkFilterRegEx="vanilla"))
    assert entry.settings["apkFilterRegEx"] == "vanilla"
    assert entry.source == "GitHub"
    assert entry.preferred_apk_index == 0
    assert entry.raw["id"] == "org.example.app"


def test_missing_preferred_index_is_minus_one_like_obtainium():
    raw = raw_entry()
    raw["preferredApkIndex"] = None
    assert parse_entry(raw).preferred_apk_index == -1


def test_pack_lookup_by_id():
    pack = parse_pack({"apps": [raw_entry()], "settings": {}}, "v7.19.0", "standard")
    assert isinstance(pack, Pack)
    assert pack.by_id("org.example.app").name == "App"
    assert pack.by_id("nope") is None


def test_inline_source_becomes_an_entry():
    entry = entry_from_source("obtainium", {
        "url": "https://github.com/ImranR98/Obtainium", "overrideSource": "GitHub",
        "additionalSettings": {"apkFilterRegEx": "fdroid", "invertAPKFilter": True, "sortMethodChoice": "date"},
    })
    assert (entry.id, entry.source, entry.raw) == ("obtainium", "GitHub", {})
    assert refusal_reasons(entry) == []


def test_a_plain_entry_is_not_refused():
    assert refusal_reasons(parse_entry(raw_entry(verifyLatestTag=True, filterByLinkText=False))) == []


def test_refusals_are_all_reported():
    raw = raw_entry(includeZips=True, zippedApkFilterRegEx="x", sortMethodChoice="smartname", someNewSetting=1)
    reasons = refusal_reasons(parse_entry(raw))
    assert "includeZips is on" in reasons
    assert "zippedApkFilterRegEx is set" in reasons
    assert "sortMethodChoice is 'smartname', not 'date'" in reasons
    assert "unknown setting someNewSetting" in reasons


def test_unsupported_source_types_are_refused():
    raw = raw_entry()
    raw["overrideSource"] = "GitLab"
    assert "source type GitLab is not supported (only GitHub and HTML)" in refusal_reasons(parse_entry(raw))


def test_missing_sort_method_means_obtainiums_default_and_is_refused():
    raw = raw_entry()
    settings = json.loads(raw["additionalSettings"])
    del settings["sortMethodChoice"]
    raw["additionalSettings"] = json.dumps(settings)
    assert "sortMethodChoice is 'smartname-datefallback', not 'date'" in refusal_reasons(parse_entry(raw))


def test_html_entries_have_no_sort_method_and_are_not_refused_for_it():
    raw = raw_entry()
    settings = json.loads(raw["additionalSettings"])
    del settings["sortMethodChoice"]
    raw["additionalSettings"] = json.dumps(settings)
    raw["overrideSource"] = "HTML"
    assert refusal_reasons(parse_entry(raw)) == []


def test_unknown_intermediate_step_keys_are_refused():
    step = {"customLinkFilterRegex": "x", "somethingNew": True}
    raw = raw_entry(intermediateLink=[step])
    raw["overrideSource"] = "HTML"
    assert "unknown intermediate-link setting somethingNew" in refusal_reasons(parse_entry(raw))


def test_a_malformed_entry_is_kept_and_refused_with_the_reason():
    broken = raw_entry()
    broken["additionalSettings"] = "{not json"
    pack = parse_pack({"apps": [broken, raw_entry() | {"id": "org.example.other"}]}, "v7.19.0", "standard")
    (reason,) = refusal_reasons(pack.by_id("org.example.app"))
    assert reason.startswith("the pack's entry is malformed (JSONDecodeError: ")
    assert refusal_reasons(pack.by_id("org.example.other")) == []
