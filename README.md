[![codecov](https://codecov.io/gh/schizza/async-bakalari-api3/graph/badge.svg?token=KC2WYAOLOP)](https://codecov.io/gh/schizza/async-bakalari-api3)

[CHANGELOG](https://github.com/schizza/async-bakalari-api3/blob/main/CHANGELOG.md)

🇨🇿 Full documentation (czech) on [this site](https://async-bakalari-api.schizza.cz)

# async Bakalari API

Asynchronous client for schools involved to Bakalari API v3 endpoints.

***Still under development.***

Features that are stable and working:

- CLI application `bakalari` available

- automatically login with cached `Credentials`
- fetching list of supported schools

  - supports recursive search by town
  - fetch all school or schools by town

- fetching messages
  - unread messages
  - all messages
  - download attachments for fetched messages (with auto download support)
  - search messages by ID, date, date range

- fetching grades
  - all grades
  - search grades by ID, date, date range
  - search grades by subject

- fetching timetable

- fetching homeworks
  - homeworks assigned or due in a date range
  - mark homework as finished or unfinished
  - count of homeworks still to be done, as reported by the server
  - download attachments

- fetching absence
  - per day counters and per subject percentages

- fetching school events (akce)
  - all, my or public events, optionally from a given date
  - lookup by day, date range, type and upcoming events


Any suggestions are welcomed.
