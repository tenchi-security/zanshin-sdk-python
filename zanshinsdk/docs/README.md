# Zanshin Python SDK Documentation

This section contains information about how to use methods available in the Zanshin Python SDK, along with some concepts.

## Scan Targets

`create_organization_scan_target` accepts every kind in `ScanTargetKind`. Each `ScanTarget...` helper builds the kind-specific credential fields required by the API; plain dictionaries also work. For example, an individual Cloudflare target uses `ScanTargetCLOUDFLARE(organization_id)` to send `organizationId`, while its group's API token belongs in the group credential (`{"apiToken": "..."}`). OAuth-onboarded targets such as Zoom, Slack, and Google Workspace start with an empty credential helper. `ScanTargetORACLE` requires a private `key_value` in addition to its five identity fields. Creation includes `share={"mode": "NONE"}` and `tags=[]` unless you specify them.

| Scan target helper | Required constructor arguments |
| --- | --- |
| `ScanTargetAZION` | `api_token` |
| `ScanTargetAZURE_DEVOPS` | `account_id`, `account_name` |
| `ScanTargetBITBUCKET` | `workspace_id` |
| `ScanTargetBITDEFENDER` | `company_id`, `api_key` |
| `ScanTargetCLOUDFLARE` | `organization_id` |
| `ScanTargetCROWDSTRIKE_FALCON` | `base_url`, `client_id`, `client_secret` |
| `ScanTargetDIGITAL_OCEAN` | `access_token` |
| `ScanTargetGITLAB` | `group_id` (integer) |
| `ScanTargetIBM_CLOUD` | `resource_group_id` |
| `ScanTargetJAMF_PRO` | `base_url`, `client_id`, `client_secret` |
| `ScanTargetJUMP_CLOUD` | `organization_id`, `client_id`, `client_secret` |
| `ScanTargetMONGODB_ATLAS` | `project_id` |
| `ScanTargetOKTA` | `base_url`, `client_id`, `private_key` |
| `ScanTargetORACLE` | `compartment_id`, `region`, `tenancy_id`, `user_id`, `key_fingerprint`, `key_value` |
| `ScanTargetSENTINEL_ONE` | `api_key`, `environment_url` |
| `ScanTargetSOPHOS` | `email`, `password`, `totp_seed` |
| `ScanTargetTREND_MICRO` | `api_token` |

`ScanTargetSALESFORCE` accepts an optional `custom_url`; `ScanTargetZOOM` takes no arguments during OAuth onboarding. Group credentials use different fields: for example, MongoDB Atlas uses `{"publicKey": "...", "privateKey": "..."}`, while Cloudflare uses `{"apiToken": "..."}`.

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
        share={"mode": "NONE"},
        tags=["production"],
        options={"scanMode": "BACKGROUND"},
    )
```

Use `update_organization_scan_target` to change the name, schedule, sharing, tags, notification severities, options, and other documented fields. For scan target groups, use `ScanTargetGroupKind` with `create_scan_target_group`, then `create_scan_targets_from_group` to submit the selected resources. The existing `create_scan_target_by_compartments` helper constructs an Oracle resource for that endpoint.

## Onboarding

`onboard_scan_target` creates an AWS scan target in Zanshin and deploys the Zanshin service role with CloudFormation in that AWS account. It supports AWS only. Use `create_organization_scan_target` for other kinds.

### onboard_scan_target

`boto3` is included in the current SDK installation. Configure an [AWS profile](https://boto3.amazonaws.com/v1/documentation/api/latest/guide/configuration.html#using-a-configuration-file) with CloudFormation and IAM permissions before calling this method. Pass `boto3_profile` to select it, or pass an existing `boto3_session` instead. The method returns the created scan-target dictionary.

**Usage**

```python
from zanshinsdk import Client, DAILY, ScanTargetAWS, ScanTargetKind

organization_id = "00000000-0000-0000-0000-000000000000"
account_id = "123456789012"  # Replace with your AWS account ID.

with Client() as client:
    target = client.onboard_scan_target(
        region="us-east-1",
        organization_id=organization_id,
        kind=ScanTargetKind.AWS,
        name="AWS account",
        credential=ScanTargetAWS(account_id),
        schedule=DAILY,
        boto3_profile="default",
    )
    print(target["id"])
```
---

#### Minimum required Amazon Web Services (AWS) IAM Privileges

The minimum required privileges that you need in your boto3 profile to deploy sucessfully the CloudFormation for Zanshin Tenchi Service Role are below:
```json
{
	"Version": "2012-10-17",
	"Statement": [{
			"Sid": "PrivCloudFormation",
			"Action": [
				"cloudformation:CreateStack",
				"cloudformation:DescribeStacks"
			],
			"Effect": "Allow",
			"Resource": "*"

		},
		{
			"Sid": "IAMRole",
			"Action": [
				"iam:GetRole",
				"iam:CreateRole",
				"iam:PutRolePolicy",
				"iam:AttachRolePolicy"
			],
			"Effect": "Allow",
			"Resource": "arn:aws:iam::<your Amazon Web Services (AWS) account ID|*>:role/Tenchi-Zanshin-Service-Role",
			"Condition": {
				"ForAnyValue:StringEquals": {
					"aws:CalledVia": "cloudformation.amazonaws.com"
				}
			}
		},
		{
			"Sid": "IAMPolicy",
			"Action": [
				"iam:CreatePolicy",
				"iam:CreatePolicyVersion"
			],
			"Effect": "Allow",
			"Resource": "*",
			"Condition": {
				"ForAnyValue:StringEquals": {
					"aws:CalledVia": "cloudformation.amazonaws.com"
				}
			}
		}
	]
}
```

> **Attention**
> :warning: Make sure to substitute the `your Amazon Web Services (AWS) account ID` to the correct value.
