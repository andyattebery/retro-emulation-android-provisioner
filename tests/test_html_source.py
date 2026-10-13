import json

import pytest

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.html import extract_version, resolve_html
from reap.pack.links import grab_links, links_in_lines
from reap.pack.model import PackEntry
from tests.fakenet import FakeWeb


def entry(url, **settings):
    base = {"sortMethodChoice": "date"}
    base.update(settings)
    return PackEntry("x", "X", url, "HTML", 0, base, False, {})


def test_anchor_links_are_absolute_and_keep_their_text():
    links = grab_links('<a href="/f/a-1.apk">Get it</a><a href="b-2.apk"></a>', "https://h.example/dir/", {})
    assert [(l.url, l.text) for l in links] == [
        ("https://h.example/dir/b-2.apk", "b-2.apk"),
        ("https://h.example/f/a-1.apk", "Get it"),
    ]


def test_without_a_regex_only_apk_links_are_kept_and_sorted():
    body = '<a href="x-1.10.apk">.</a><a href="x-1.9.apk">.</a><a href="notes.html">.</a>'
    assert [l.url.rsplit("/", 1)[1] for l in grab_links(body, "https://h.example/", {})] == ["x-1.9.apk", "x-1.10.apk"]


def test_custom_regex_tests_the_decoded_url_or_the_text():
    body = '<a href="/dl/My%20App.apk">Download stable</a><a href="/dl/other.apk">Nightly</a>'
    by_url = grab_links(body, "https://h.example/", {"customLinkFilterRegex": "My App"})
    by_text = grab_links(body, "https://h.example/", {"customLinkFilterRegex": "stable", "filterByLinkText": True})
    assert [l.url for l in by_url] == ["https://h.example/dl/My%20App.apk"]
    assert [l.url for l in by_text] == ["https://h.example/dl/My%20App.apk"]


def test_json_body_contributes_urls_from_its_strings():
    body = json.dumps({"assets": [{"browser_download_url": "https://git.example/Eden-Android-1.0-standard.apk"}]})
    links = grab_links(body, "https://stable.example/latest/release.json", {"customLinkFilterRegex": r"Eden-Android-.*-standard\.apk$"})
    assert [l.url for l in links] == ["https://git.example/Eden-Android-1.0-standard.apk"]


def test_match_outside_a_tags_merges_text_and_attribute_urls():
    body = '<a href="/a.apk">a</a> see https://h.example/b.apk. <div data-x="/c.apk"></div>'
    links = grab_links(body, "https://h.example/", {"matchLinksOutsideATags": True})
    assert sorted(l.url for l in links) == ["https://h.example/a.apk", "https://h.example/b.apk", "https://h.example/c.apk"]


def test_trailing_punctuation_is_trimmed_from_text_urls():
    assert [l.url for l in links_in_lines("get https://h.example/a.apk, now")] == ["https://h.example/a.apk"]


def test_sort_by_last_segment_and_reverse():
    body = '<a href="/z/app-2.apk">.</a><a href="/a/app-10.apk">.</a>'
    links = grab_links(body, "https://h.example/", {"sortByLastLinkSegment": True, "reverseSort": True})
    assert [l.url for l in links] == ["https://h.example/a/app-10.apk", "https://h.example/z/app-2.apk"]


def test_intermediate_steps_then_last_link_like_retroarch():
    root = "https://buildbot.example/stable"
    web = FakeWeb({
        root: '<a href="/stable/1.21.0/">1.21.0</a><a href="/stable/1.22.2/">1.22.2</a>',
        "https://buildbot.example/stable/1.22.2/": '<a href="/stable/1.22.2/android/">android</a>',
        "https://buildbot.example/stable/1.22.2/android/":
            '<a href="/stable/1.22.2/android/RetroArch.apk">a</a><a href="/stable/1.22.2/android/RetroArch_aarch64.apk">b</a>',
    })
    e = entry(root, intermediateLink=[
        {"customLinkFilterRegex": r"/stable/\d+\.\d+\.\d+/"},
        {"customLinkFilterRegex": r"/stable/\d+\.\d+\.\d+/android/"},
    ], customLinkFilterRegex=r"/stable/\d+\.\d+\.\d+/android/RetroArch_aarch64.apk", skipSort=True,
       versionExtractionRegEx=r"\d+\.\d+\.\d+")
    found = resolve_html(e, Http(transport=web), ("arm64-v8a",))
    assert [(x.name, x.url) for x in found.candidates] == [
        ("RetroArch_aarch64.apk", "https://buildbot.example/stable/1.22.2/android/RetroArch_aarch64.apk")]
    assert found.version == "1.22.2"


def test_steps_without_a_regex_are_skipped():
    web = FakeWeb({"https://h.example/": '<a href="/a-1.apk">a</a>'})
    found = resolve_html(entry("https://h.example/", intermediateLink=[{"customLinkFilterRegex": ""}]), Http(transport=web), ())
    assert found.candidates[0].name == "a-1.apk"


def test_no_matching_link_is_an_error():
    web = FakeWeb({"https://h.example/": "<p>nothing</p>"})
    with pytest.raises(ResolveError, match="no APK link"):
        resolve_html(entry("https://h.example/"), Http(transport=web), ())


def test_entry_headers_are_sent_user_agent_included():
    web = FakeWeb({
        "https://h.example/": '<a href="/next/">next</a>',
        "https://h.example/next/": '<a href="/a.apk">a</a>',
    })
    e = entry("https://h.example/", intermediateLink=[{"customLinkFilterRegex": "/next/"}],
              requestHeader=[{"requestHeader": "User-Agent: Obtainium/1.0"}, {"requestHeader": "X-Key: a:b"}])
    resolve_html(e, Http(transport=web), ())
    assert [(h["user-agent"], h["x-key"]) for _url, h in web.requests] == [("Obtainium/1.0", "a:b")] * 2


def test_extract_version_with_match_groups():
    assert extract_version(r"/(\d+)_(\d+)_(\d+)/ppsspp\.apk$", "$1.$2.$3", "https://x/files/1_19_3/ppsspp.apk") == "1.19.3"
    assert extract_version(r"dolphin-(.+)\.apk", "1", "dolphin-2509.apk") == "2509"
    assert extract_version("", "", "x") is None


def test_intermediate_arch_filter_tests_the_link_url_not_its_text():
    web = FakeWeb({
        "https://h.example/": '<a href="/x_aarch64/">Next</a><a href="/x_x86_64/">Next</a>',
        "https://h.example/x_aarch64/": '<a href="/x_aarch64/a-1.apk">a</a>',
    })
    e = entry("https://h.example/", intermediateLink=[{"customLinkFilterRegex": "/x_", "autoLinkFilterByArch": True}])
    found = resolve_html(e, Http(transport=web), ("arm64-v8a",))
    assert found.candidates[0].url == "https://h.example/x_aarch64/a-1.apk"
