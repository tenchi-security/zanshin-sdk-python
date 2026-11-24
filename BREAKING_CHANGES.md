# Breaking changes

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
