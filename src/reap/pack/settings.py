"""Which entry settings reap implements, ignores or refuses (docs/topics/pack.md#settings-reap-refuses)."""

from __future__ import annotations

from reap.pack.model import PackEntry

SUPPORTED_SOURCES = ("GitHub", "HTML")
OBTAINIUM_DEFAULT_SORT = "smartname-datefallback"
IMPLEMENTED = {
    "includePrereleases", "fallbackToOlderReleases", "filterReleaseTitlesByRegEx",
    "filterReleaseNotesByRegEx", "verifyLatestTag", "sortMethodChoice", "apkFilterRegEx",
    "invertAPKFilter", "autoApkFilterByArch", "trackOnly", "intermediateLink",
    "customLinkFilterRegex", "filterByLinkText", "matchLinksOutsideATags", "skipSort",
    "reverseSort", "sortByLastLinkSegment", "requestHeader", "versionExtractionRegEx",
    "matchGroupToUse", "versionExtractWholePage",
}
IGNORED = {
    "about", "appName", "appAuthor", "versionDetection", "releaseTitleAsVersion",
    "releaseDateAsVersion", "useVersionCodeAsOSVersion", "defaultPseudoVersioningMethod",
    "skipUpdateNotifications", "exemptFromBackgroundUpdates", "refreshBeforeDownload",
    "shizukuPretendToBeGooglePlay",
}
REFUSED_WHEN_TRUE = ("includeZips", "allowInsecure", "useLatestAssetDateAsReleaseDate", "directAPKLink")
REFUSED_WHEN_SET = ("zippedApkFilterRegEx", "github-creds", "GHReqPrefix")
STEP_KEYS = {
    "customLinkFilterRegex", "filterByLinkText", "skipSort", "reverseSort",
    "sortByLastLinkSegment", "matchLinksOutsideATags", "autoLinkFilterByArch",
}
_KNOWN = IMPLEMENTED | IGNORED | set(REFUSED_WHEN_TRUE) | set(REFUSED_WHEN_SET)


def refusal_reasons(entry: PackEntry) -> list[str]:
    if entry.problem:  # its settings couldn't be read, so they can't be checked either
        return [entry.problem]
    s = entry.settings
    reasons = []
    if entry.source not in SUPPORTED_SOURCES:
        reasons.append(f"source type {entry.source or '(none)'} is not supported (only GitHub and HTML)")
    reasons += [f"{key} is on" for key in REFUSED_WHEN_TRUE if s.get(key) is True]
    reasons += [f"{key} is set" for key in REFUSED_WHEN_SET if s.get(key)]
    if entry.source == "GitHub":
        sort = s.get("sortMethodChoice", OBTAINIUM_DEFAULT_SORT)
        if sort != "date":
            reasons.append(f"sortMethodChoice is {sort!r}, not 'date'")
    reasons += [f"unknown setting {key}" for key in sorted(set(s) - _KNOWN)]
    for step in s.get("intermediateLink") or []:
        reasons += [f"unknown intermediate-link setting {key}" for key in sorted(set(step) - STEP_KEYS)]
    return reasons
