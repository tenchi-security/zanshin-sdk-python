# API Reference

The public entry point is `zanshinsdk.Client`. Most methods return decoded JSON dictionaries or iterators of dictionaries; a few return scalar values or `httpx.Response` objects. Browse the [workflow guide](workflows.md) for complete usage examples.

`get_organization_following_request_token()` accepts the backend's raw UUID
response and returns it as a string. JSON responses remain decoded as before.

The SDK includes business searches, incidents, scan target suggestions,
notifications, assessment grades and summaries, and provider OAuth links.
Their request bodies use the field names in the Zanshin OpenAPI schema.
`handle_oauth_redirect()` returns a 301 response without following it; normally
the OAuth provider calls this endpoint in the user's browser instead.
For other API operations, `Client.request()` accepts an origin-relative path,
query parameters, and a JSON body and returns the raw HTTPX response.
`iter_organization_scan_target_scans()` follows continuation cursors and accepts
an optional `size` argument.

The SDK retains `create_organization()`, `delete_organization()`,
`get_organization_following_request()`, `create_alert_comment()`, and
`download_document()` for compatibility, but their routes are not present in
the supplied OpenAPI specification. Availability may vary by deployment.

## Client

::: zanshinsdk.client.Client
    options:
      inherited_members: true
      show_if_no_docstring: true

## Scan Schedules

::: zanshinsdk.client.ScanTargetSchedule

## Enums

::: zanshinsdk.common.enums

## Credential Helpers

::: zanshinsdk.common.targets
