# Common Workflows

These examples assume that you have [installed the SDK and configured an API key](how-to-start.md). They use the synchronous `Client` and close it after each task.

## List Organizations

```python
from zanshinsdk import Client

with Client() as client:
    for organization in client.iter_organizations():
        print(organization["id"], organization.get("name"))
```

Methods named `iter_*` return iterators over decoded JSON dictionaries. They fetch the first page when iteration begins, then request later pages as needed. Use `size` to control the requested page size; you do not need to manage cursors for these methods.

## Inspect a Scan Target

Replace the organization ID with one from `iter_organizations()`:

```python
from zanshinsdk import Client

organization_id = "00000000-0000-0000-0000-000000000000"

with Client() as client:
    for target in client.iter_organization_scan_targets(organization_id, size=100):
        print(target["id"], target.get("name"), target.get("kind"))
```

## Filter Alerts

Filtering is handled by the SDK, while pagination remains automatic. This example asks for open high-severity alerts:

```python
from zanshinsdk import AlertSeverity, AlertState, Client

organization_id = "00000000-0000-0000-0000-000000000000"

with Client() as client:
    for alert in client.iter_alerts(
        organization_id,
        states=[AlertState.OPEN],
        severities=[AlertSeverity.HIGH],
        size=100,
    ):
        print(alert["id"], alert.get("severity"))
```

Other filters include `scan_target_ids`, `scan_target_tags`, date ranges, and `search`. See [`Client.iter_alerts`](reference.md) for the full signature.

## Handle Failures

HTTP errors, connection failures, and invalid local arguments are different cases. The SDK calls `raise_for_status()` before returning an HTTP response.

```python
import httpx
from zanshinsdk import Client

try:
    with Client() as client:
        print(client.get_me())
except httpx.HTTPStatusError as error:
    print(f"Zanshin API returned HTTP {error.response.status_code}")
except httpx.RequestError as error:
    print(f"Connection failed: {type(error).__name__}")
except ValueError as error:
    print(f"Invalid input or configuration: {error}")
```

Avoid logging API keys, credentials, or full request URLs from failures. Authentication failures commonly surface as HTTP 401 or 403; check the key and access permissions before retrying.
