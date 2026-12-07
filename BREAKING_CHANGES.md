# Breaking changes

## Document creation and webhook metrics routes

`create_document()` now posts to `/organizations/{organizationId}/documents`
instead of the singular `/organization/...` path.
`get_organization_webhook_metrics()` now uses GET instead of POST, matching the
current OpenAPI specification.
Alert history now sends its page size as the `size` query parameter rather than
`pageSize`, and follows cursor-based responses when supplied by the API.

## Consistent enum names

The public enum names now use singular nouns and descriptive `Order` suffixes:

| Previous name | Canonical name |
| --- | --- |
| `Roles` | `Role` |
| `Languages` | `Language` |
| `AlertsOrderOpts` | `AlertOrder` |
| `GroupedAlertOrderOpts` | `GroupedAlertOrder` |
| `SortOpts` | `SortOrder` |

New code should import and reference the canonical names:

```python
import zanshinsdk

language = zanshinsdk.Language.EN_US
order = zanshinsdk.AlertOrder.SEVERITY
sort = zanshinsdk.SortOrder.DESC
role = zanshinsdk.Role.ADMIN
```

The previous names remain available as compatibility aliases from
`zanshinsdk`, `zanshinsdk.client`, and `zanshinsdk.common.enums`. Existing
runtime behavior and enum values are unchanged.

Consumers should migrate imports and type annotations to the canonical names.
The aliases allow this migration to happen incrementally, but they may be
removed in a future major release.
