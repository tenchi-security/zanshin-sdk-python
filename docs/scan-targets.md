# Scan Targets

Use `iter_organization_scan_targets()` to list existing targets. Creating a target writes to your organization, so start with a [read-only example](workflows.md#inspect-a-scan-target) if you are exploring the SDK.

## Create a Target

Pass a `ScanTargetKind` and the matching `ScanTarget...` credential helper. The helper builds the API's kind-specific credential fields. For a domain you control:

```python
from zanshinsdk import Client, ScanTargetDOMAIN, ScanTargetKind

organization_id = "00000000-0000-0000-0000-000000000000"
domain = "your-domain.example"

with Client() as client:
    target = client.create_organization_scan_target(
        organization_id,
        ScanTargetKind.DOMAIN,
        domain,
        ScanTargetDOMAIN(domain),
        tags=["production"],
    )
    print(target["id"])
```

Replace both placeholders before running. `create_organization_scan_target()` defaults to no sharing, no tags, and the `DAILY` schedule; pass `share`, `tags`, `schedule`, or `options` when needed. A plain credential dictionary is also accepted for any kind.

The [credential guide](https://github.com/tenchi-security/zanshin-sdk-python/blob/main/zanshinsdk/docs/README.md#scan-targets) lists helper constructors for all current scan-target kinds. Some group credentials differ from individual target credentials; see [`ScanTargetGroupKind`](reference.md) and the relevant API operation before creating a group.

## AWS CloudFormation Onboarding

`Client.onboard_scan_target()` is a separate convenience method for **AWS targets only**. It creates a Zanshin target and deploys a CloudFormation stack and IAM role in your AWS account. It requires `boto3` (included in the current package dependencies), a configured AWS profile or session, and CloudFormation/IAM permissions. Review the [onboarding guide](https://github.com/tenchi-security/zanshin-sdk-python/blob/main/zanshinsdk/docs/README.md#onboarding) before using it. Other target kinds use `create_organization_scan_target()` or their group/OAuth workflows; they do not use AWS onboarding.
