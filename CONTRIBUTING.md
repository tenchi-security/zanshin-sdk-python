# Contributing

Discuss substantial changes with the maintainers before opening a pull request, and follow the repository's code of conduct.

## Development Setup

This repository uses [Poetry](https://python-poetry.org/docs/) 2.2.1 (the version used for `poetry.lock`) and supports Python 3.10 or newer. From the repository root:

```sh
poetry install
```

Keep API keys and cloud credentials out of source, tests, and commits. The normal test suite uses mocked API responses and does not require `~/.tenchi/config` or a live Zanshin organization.

## Checks

```sh
make test
make coverage
make lint
make docs
```

`make coverage` enforces 100% line and branch coverage for the SDK source. `make docs` builds the MkDocs site in strict mode. Update the [README](README.md), task guides in `docs/`, and generated API reference inputs when public behavior changes; keep examples runnable and avoid real credentials in them.

Include focused tests for new behavior. A live API test is a separate, explicitly authorized task: use disposable resources and clean them up even when the test fails.

## Live read-only tests

`zanshinsdk/tests/test_live_organizations.py` exercises the SDK's public `get_*`
and `iter_*` methods against the real API. These tests are skipped unless both
`ZANSHIN_LIVE_TESTS=1` and `ZANSHIN_API_KEY` are set. Supply the key securely
through your environment, never through source files or command-line arguments.

```sh
ZANSHIN_LIVE_TESTS=1 .venv/bin/python -m unittest -v zanshinsdk.tests.test_live_organizations
```

Set `ZANSHIN_LIVE_ORGANIZATION_ID` to select the organization directly, without
requiring it to appear in the sampled list. Optionally set
`ZANSHIN_LIVE_ORGANIZATION_NAME` to verify its expected name. Without an ID,
the suite searches the first two pages by this name (default: Nice Rock).
The suite also includes account and global reads.
Overtime summaries send yesterday's and today's UTC dates, and compliance
summaries select the `ciscontrols` framework version `8.0` to satisfy required
request filters. Assessment discovery supplies the required `questionnaireIds`
and `statuses` arrays and samples received assessments using `senderIds: []`.
Lists fetch at most two pages each, normally with two items per
page; individual alert history requires at least 100 items per page. Endpoints
without SDK pagination support make one request and may return larger lists.
Direct-array responses are also accepted, as in the SDK paginator; they have
no continuation cursor and may exceed the requested page size.
This is a per-listing limit, not a two-request limit for the entire suite.
The tests exercise the SDK's real iterators and stop before sending a third
page request. A second page can only be checked when the API returns enough
data. HTTP errors, including authorization failures, fail the tests rather than
being treated as unavailable resources.

Dependent reads select existing resources from the first two pages of their
parent listing. When a listing is empty or no compatible provider is sampled,
the dependent test is skipped with a reason; the suite never creates fixtures.
If the organization is not in the sampled organization pages, set
`ZANSHIN_LIVE_ORGANIZATION_ID` to its ID. Attachment reads require
`ZANSHIN_LIVE_ATTACHMENT_ID`, since the SDK has no attachment-list method.
Business search and dependent reads require `ZANSHIN_LIVE_BUSINESS_SEARCH_TERM`.
Generic and provider-specific OAuth links and AI-generated question summaries are excluded
from the live suite because they require an explicit target or may initiate work.
Shared parent-list samples are cached for dependent reads during one run.

Do not enable these tests for the ordinary unit-test or coverage run. They
require an explicitly authorized account and can read sensitive account and
organization data. They do not print response bodies, follow returned download
or OAuth URLs, or execute create, update, delete, scan, or acceptance operations.

## Live disposable-resource tests

`zanshinsdk/tests/test_live_write_resources.py` creates, updates, and deletes
uniquely named contacts, roles, and webhooks. It requires explicit authorization
and `ZANSHIN_LIVE_WRITE_TESTS=1`, `ZANSHIN_API_KEY`, `ZANSHIN_API_URL`, and
`ZANSHIN_LIVE_ORGANIZATION_ID`. The role grants no permissions and the webhook
uses an `.invalid` address and a unique, nonexistent event. Cleanup runs even when a
test fails; a cleanup failure or uncertain creation must be investigated.
