"""The Obtainium import step (docs/topics/obtainium.md#import, docs/architecture.md#steps)."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from reap.appdata import Apps, TurnsOff
from reap.config.secrets import NONE, OBTAINIUM_TOKEN
from reap.device.facts import PackageInfo, package_info
from reap.install.step import AppsPlan
from reap.obtainium.applist import AppList, form_hash, has_arrived, lacking, pack_entries, read_list
from reap.obtainium.link import LinkTooLong, PackLink, pack_links, send
from reap.pack.fetch import asset_name
from reap.run import Asked, DeviceRun, Outcome, StepPlan

sleep = time.sleep  # the wait for the tap; tests replace it
LOOKS, BETWEEN = 25, 2  # about a minute, with the time each look takes
NAMED = 5  # how many entries `plan` names

SKIPPED = "Obtainium import skipped: Obtainium is not installed"
TOKEN_WAITS = "obtainium: your config has a GitHub token for it, which isn't sent: reap can't hand it over yet"
# Why the pack is sent (docs/topics/obtainium.md#when-it-is-sent). `plan` prints the reason under the import line.
REIMPORT = "--reimport"
NOT_SENT = "not sent to this device before"
NOT_INSTALLED = "Obtainium isn't installed yet, and a new install starts with an empty app list"
REINSTALLED = "Obtainium was reinstalled (its firstInstallTime changed), so its app list is empty"
EMPTIED = "Obtainium's app list is empty now"


def _by_hand(tag: str, why: Exception) -> str:
    """The pack can't be sent: why, and the pack's own way in (docs/topics/obtainium.md#how-long-a-link-can-be)."""
    return (
        f"obtainium import: pack {tag} can't be sent: {why}. On the device, download {asset_name(tag)} from"
        f" https://github.com/RJNY/Obtainium-Emulation-Pack/releases/tag/{tag} and choose it in Obtainium under Import/export,"
        " Obtainium import. If `reap plan` still says this afterwards, set `obtainium.import: false`"
    )


def _tap(count: int) -> str:
    """The tap an import of `count` links needs."""
    return f"Continue in its Import apps dialog{f' {count} times, once for each part' if count > 1 else ''}"


def _names(entries: list[Any]) -> str:
    return ", ".join(str(entry.get("name") or entry["id"]) for entry in entries)


def _missing_parts(sent: list[dict], apps: dict) -> list[int]:
    """The links that didn't arrive, by number."""
    return [number for number, part in enumerate(sent, 1) if not has_arrived(part["lacked"], apps)]


def _parts(numbers: list[int]) -> str:
    return f"part{'s' if len(numbers) > 1 else ''} {' and '.join(map(str, numbers))}"


def _missed(record: dict, apps: dict) -> str:
    """The pack was sent, and the list still lacks some of it."""
    sent, date = record.get("sent") or [], record["sent_at"][:10]
    missing = _missing_parts(sent, apps)
    if 0 < len(missing) < len(sent):
        why = f"sent on {date} in {len(sent)} parts, but {_parts(missing)} didn't arrive in Obtainium's app list"
    else:
        why = f"sent on {date}, but it isn't in Obtainium's app list"
    return f"{why}. If you don't want it there, set `obtainium.import: false`"


@dataclass(frozen=True)
class _Seen:
    """What reap knows of this Obtainium: its list, and its own record of what it sent to it."""

    record: dict | None  # of any import to this device
    info: PackageInfo | None  # None: not installed, or dumpsys doesn't find it, which counts the same, as for RetroArch's cores
    list: AppList

    @property
    def first_install_time(self) -> str | None:
        return self.info.first_install_time if self.info else None

    def arrived(self) -> dict[str, str]:
        """The entries that arrived in this install's list, by id, each with the form it arrived in."""
        # An empty firstInstallTime (dumpsys printed none) is compared like any other value, so the record settles.
        if not self.record or self.first_install_time != self.record.get("obtainium_first_install_time") or self.list.apps == {}:
            return {}
        arrived = dict(self.record.get("arrived") or {})
        for part in self.record.get("sent") or []:
            if self.list.apps and has_arrived(part["lacked"], self.list.apps):
                arrived.update(part["entries"])
        return arrived

    def unseen(self, entries: dict[str, Any]) -> set[str]:
        """The entries whose present form reap has reason to think isn't in this install's list: one that arrived in another form, which
        the pack has changed since, and one that was otherwise in the list at a send that hasn't arrived."""
        if not self.record or not self.list.apps or self.first_install_time != self.record.get("obtainium_first_install_time"):
            return set()
        sent = self.record.get("sent") or []
        waiting = {id for number in _missing_parts(sent, self.list.apps) for id, differed in (sent[number - 1]["lacked"] or {}).items() if differed}
        return waiting | {id for id, form in self.arrived().items() if id in entries and form != form_hash(entries[id])}


def _look(run: DeviceRun, package: str) -> _Seen:
    record = run.state.data.get("obtainium_import")
    if package not in run.installed:
        return _Seen(record, None, AppList(None))
    return _Seen(record, package_info(run.device, package), read_list(run.device, package))


def _token(run: DeviceRun) -> str:
    """Where your config says Obtainium's GitHub token is, or `none`. Nothing is looked up: reap has no use for the token yet."""
    section, key = OBTAINIUM_TOKEN
    return run.values[section].get(key, NONE)


class ObtainiumImportStep:
    name = "obtainium import"

    def __init__(self, reimport: bool = False):
        self._reimport = reimport
        self._apps = Apps()

    def _turns_off(self) -> TurnsOff | None:
        """What Obtainium turns off itself in an entry, by its stored scan."""
        stored = self._apps.stored("obtainium")
        return stored.facts.places["app_data"].turns_off if stored is not None else None

    def _reason(self, run: DeviceRun, seen: _Seen) -> str | None:
        """Why the pack is sent, the first reason that holds; None when nothing but the list itself can tell."""
        record = seen.record
        if self._reimport:
            return REIMPORT
        if not record:
            return NOT_SENT
        if seen.info is None:  # not installed yet: the apps step installs it in this run
            return NOT_INSTALLED
        if seen.first_install_time != record.get("obtainium_first_install_time"):
            return REINSTALLED
        if seen.list.apps == {} and record.get("arrived"):
            return EMPTIED
        if record.get("tag") != run.pack.tag:
            return f"the pack tag changed from {record.get('tag')}"
        return None

    def _due(self, run: DeviceRun, seen: _Seen) -> list[Any]:
        """The entries to send, as published and in the pack's order."""
        published = list(run.pack.published)
        if self._reimport or seen.list.apps is None:
            return published
        entries, arrived = pack_entries(published), seen.arrived()
        due = [id for id in lacking(entries, seen.list.apps, self._turns_off(), seen.unseen(entries)) if arrived.get(id) != form_hash(entries[id])]
        return published if len(due) == len(entries) else [entries[id] for id in due]

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        plan = self._plan_import(run, earlier)
        if _token(run) != NONE and run.values["apps"]["obtainium"]["package"] in earlier["apps"].data.installed_after(run.installed):
            plan.notes.append(TOKEN_WAITS)
        return plan

    def _plan_import(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        if not run.values["obtainium"]["import"]:
            return StepPlan(self.name)
        apps: AppsPlan = earlier["apps"].data
        package = run.values["apps"]["obtainium"]["package"]
        if package not in apps.installed_after(run.installed):
            return StepPlan(self.name, notes=[SKIPPED])
        seen = _look(run, package)
        reason, missed = self._reason(run, seen), False
        if seen.list.apps is None and reason is None:
            return self._unseen(seen)
        due = self._due(run, seen)
        if not due:
            return StepPlan(self.name)
        if reason is None:
            reason, missed = _missed(seen.record, seen.list.apps), True
        try:
            links = pack_links(due)
        except LinkTooLong as exc:
            problem = _by_hand(run.pack.tag, exc)
            asked = Asked("obtainium", problem.removeprefix("obtainium import: "), unseen=True)
            return StepPlan(self.name, problems=[problem], asked=[asked])
        asked = [Asked("obtainium", f"tap {_tap(len(links))} (pack {run.pack.tag}, sent {seen.record['sent_at'][:10]});"
                                    " if it isn't open, reap apply opens it again", unseen=False)] if missed else []
        parts, each = (f" in {len(links)} parts, since it's too long for one link", ", once for each") if len(links) > 1 else ("", "")
        total = len(run.pack.published)
        what = f"pack {run.pack.tag}" if len(due) == total else f"{len(due)} of pack {run.pack.tag}'s {total} apps"
        lines = [
            f"  {'import':<16} {what} into Obtainium{parts}; you tap Continue in its Import apps dialog{each}",
            f"  {'':<16} {reason}",
        ]
        if len(due) < total and len(due) <= NAMED:
            lines.append(f"  {'':<16} {_names(due)}")
        return StepPlan(self.name, data=links, lines=lines, changes=True, asked=asked)

    def _unseen(self, seen: _Seen) -> StepPlan:
        """The pack was sent on an earlier run, and reap can't read the list to see it there."""
        tag, date = seen.record["tag"], seen.record["sent_at"][:10]
        count = len(seen.record.get("sent") or [1])
        asked = Asked("obtainium", f"tap {_tap(count)}, if you haven't (pack {tag}, sent {date});"
                                   " reap apply --reimport opens it again", unseen=True)
        note = f"obtainium import: pack {tag} was sent on {date}, and reap can't see whether it arrived: {seen.list.why}"
        return StepPlan(self.name, notes=[note], asked=[asked])

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        if not plan.changes:
            return []
        package = run.values["apps"]["obtainium"]["package"]
        if package not in run.installed:  # its install failed
            return [Outcome(False, "obtainium import: Obtainium isn't installed, so the pack was not sent")]
        links: list[PackLink] = plan.data
        seen = _look(run, package)
        for number, each in enumerate(links, 1):
            error = send(run.device, each.link)
            if error:
                part = f", part {number} of {len(links)}" if len(links) > 1 else ""
                return [Outcome(False, f"obtainium import{part}: {error}")]
        sent = self._record(run, seen, links)
        return [self._outcome(run, package, links, sent, seen.list)]

    def _record(self, run: DeviceRun, seen: _Seen, links: list[PackLink]) -> list[dict]:
        """What was sent, and what the list lacked of it just before."""
        entries, apps = pack_entries(run.pack.published), seen.list.apps
        if apps is None and seen.list.no_folder:
            apps = {}
        lacks = None if apps is None else lacking(entries, apps, self._turns_off(), seen.unseen(entries))
        sent = []
        for each in links:
            ids = pack_entries(each.entries)
            lacked = None if lacks is None else {id: lacks[id] for id in ids if id in lacks}
            sent.append({"entries": {id: form_hash(entry) for id, entry in ids.items()}, "lacked": lacked})
        # What is sent now is asked for again, whether or not it had arrived before; what the list holds needs no asking.
        again = {id for part in sent for id in part["entries"]}
        arrived = {id: form for id, form in seen.arrived().items() if id not in again}
        if lacks is not None:
            arrived.update({id: form_hash(entry) for id, entry in entries.items() if id not in lacks})
        run.state.record_obtainium_import(run.pack.tag, seen.first_install_time, arrived, sent)
        return sent

    def _outcome(self, run: DeviceRun, package: str, links: list[PackLink], sent: list[dict], before: AppList) -> Outcome:
        """Waits for your tap where reap can see it, and says what became of the import."""
        tag, count = run.pack.tag, len(links)
        message = f"sent pack {tag} to Obtainium{f' in {count} parts' if count > 1 else ''}"
        if not any(part["lacked"] for part in sent):
            why = before.why or "its app list already had all of it"
            return Outcome(True, f"{message}. Tap {_tap(count)}; reap can't check that you did: {why}", pending=True)
        print(f"{run.facts.serial}: waiting up to a minute for you to tap {_tap(count)}", file=run.ctx.out, flush=True)
        entries = {id: entry for each in links for id, entry in pack_entries(each.entries).items()}
        now = self._wait(run, package, entries, sent)
        if now.apps is None:
            return Outcome(True, f"{message}. Tap {_tap(count)}; reap can't check that you did: {now.why}", pending=True)
        for part in sent:
            if has_arrived(part["lacked"], now.apps):
                run.state.record_obtainium_arrived(part["entries"])
        missing = _missing_parts(sent, now.apps)
        if missing:
            which = f"{_parts(missing)} {'are' if len(missing) > 1 else 'is'}n't" if len(missing) < count else "it isn't"
            return Outcome(True, f"{message}, but {which} in its app list yet. Tap {_tap(len(missing))};"
                                 " `reap plan` lists the import until it's there", pending=True)
        total, lacks = len(run.pack.published), lacking(entries, now.apps, self._turns_off())
        what = f"pack {tag}'s {total} apps" if len(entries) == total else f"the {len(entries)} app{'' if len(entries) == 1 else 's'} sent from pack {tag}"
        wrong = f", but not as the pack has them: {_names([entries[id] for id in lacks])}" if lacks else ""
        return Outcome(True, f"Obtainium has {what}{wrong}")

    def _wait(self, run: DeviceRun, package: str, entries: dict[str, Any], sent: list[dict]) -> AppList:
        """The list once every link has arrived, or as it is when the time is up."""
        lacks = None
        for _look_again in range(LOOKS):
            sleep(BETWEEN)
            now = read_list(run.device, package)
            if now.apps is None:
                continue
            before, lacks = lacks, lacking(entries, now.apps, self._turns_off())
            # Obtainium writes a link's entries side by side, so the last ones may be there a look later than the first.
            if not _missing_parts(sent, now.apps) and (not lacks or lacks == before):
                break
        return now
