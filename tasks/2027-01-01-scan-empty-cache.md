# An ES-DE scan on an empty source cache

## Status: Done
Started: ~2027-01-01 17:00 CST · Updated: 2027-01-01 17:12 CST
`reap-scan apps scan esde` works where `var/sources/` has never held ES-DE's source.

## Goal
A scanner's search by text (`lines_holding`) opens only the files it fetched.

## Decisions
- The cause: `GitTree.lines_holding` fetched the files under a prefix, and `GitCache.lines_holding` had git search
  `*.cpp` and `*.h` of the whole commit, then dropped what wasn't wanted. `external/rapidjson/example/parsebyparts/parsebyparts.cpp`
  (blob ff735394) was the first file git opened that had never been fetched. Only ES-DE's sweep passes a prefix, so only it failed.
- `GitCache.lines_holding` takes the endings and the prefix instead of a list of paths, and gives git one pathspec for each
  ending (`es-app/src/*.[cC][pP][pP]`). That matches the same files the tree fetches, in one call with a short command line.
  Not the paths themselves: hundreds may not fit a command line, and `git grep` has no `--pathspec-from-file`. Not batches
  of paths either: several calls where one does.
- The prefix is escaped, since in every Tree it is text, not a pattern.

## Progress
- ~2027-01-01 17:05 CST: reproduced in a scratch clone without `var/`; the new test failed with the same error.
- 2027-01-01 17:12 CST: fixed. In the scratch clone, each on an empty cache: `apps scan esde` says no change, and `--reviewed` reproduces
  the stored scans of ES-DE and Obtainium, and `cores scan` of gambatte, handy, mednafen_ngp and pokemini says no change. The suite passes on 3.13 and 3.11.

## Open / blocked
Nothing.
