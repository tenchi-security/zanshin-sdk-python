import unittest
from datetime import datetime

import zanshinsdk
from zanshinsdk.common.validators import validate_base_alert_filter, validate_date


class TestCommonContract(unittest.TestCase):
    def test_legacy_enum_names_alias_canonical_names(self):
        self.assertIs(zanshinsdk.AlertsOrderOpts, zanshinsdk.AlertOrder)
        self.assertIs(zanshinsdk.GroupedAlertOrderOpts, zanshinsdk.GroupedAlertOrder)
        self.assertIs(zanshinsdk.SortOpts, zanshinsdk.SortOrder)
        self.assertIs(zanshinsdk.Roles, zanshinsdk.Role)
        self.assertIs(zanshinsdk.Languages, zanshinsdk.Language)

    def test_credential_helpers_preserve_kind_specific_fields(self):
        samples = [
            (zanshinsdk.ScanTargetAWS, ("123456789012",), {"account": "123456789012"}),
            (
                zanshinsdk.ScanTargetAZURE,
                ("app", "subscription", "directory", "secret"),
                {
                    "applicationId": "app",
                    "subscriptionId": "subscription",
                    "directoryId": "directory",
                    "secret": "secret",
                },
            ),
            (zanshinsdk.ScanTargetGCP, ("project",), {"projectId": "project"}),
            (zanshinsdk.ScanTargetHUAWEI, ("account",), {"accountId": "account"}),
            (zanshinsdk.ScanTargetDOMAIN, ("example.com",), {"domain": "example.com"}),
            (
                zanshinsdk.ScanTargetORACLE,
                ("compartment", "region", "tenancy", "user", "fingerprint", "key"),
                {
                    "compartmentId": "compartment",
                    "region": "region",
                    "tenancyId": "tenancy",
                    "userId": "user",
                    "keyFingerprint": "fingerprint",
                    "keyValue": "key",
                },
            ),
            (
                zanshinsdk.ScanTargetGroupCredentialListORACLE,
                ("region", "tenancy", "user", "fingerprint"),
                {
                    "region": "region",
                    "tenancyId": "tenancy",
                    "userId": "user",
                    "keyFingerprint": "fingerprint",
                },
            ),
            (
                zanshinsdk.ScanTargetZENDESK,
                ("https://example.zendesk.com",),
                {"instanceUrl": "https://example.zendesk.com"},
            ),
            (zanshinsdk.ScanTargetGWORKSPACE, (), {}),
            (zanshinsdk.ScanTargetSLACK, (), {}),
            (
                zanshinsdk.ScanTargetBITBUCKET,
                ("workspace",),
                {"workspaceId": "workspace"},
            ),
            (
                zanshinsdk.ScanTargetJIRA,
                ("https://example.atlassian.net",),
                {"jiraUrl": "https://example.atlassian.net"},
            ),
            (zanshinsdk.ScanTargetGITLAB, (1234,), {"groupId": 1234}),
            (zanshinsdk.ScanTargetSALESFORCE, (), {}),
            (
                zanshinsdk.ScanTargetSALESFORCE,
                ("https://example.salesforce.com",),
                {"customUrl": "https://example.salesforce.com"},
            ),
            (
                zanshinsdk.ScanTargetMS365,
                ("app", "tenant", "secret"),
                {"applicationId": "app", "tenantId": "tenant", "secret": "secret"},
            ),
            (
                zanshinsdk.ScanTargetGITHUB,
                ("example", "installation"),
                {"organizationName": "example", "installationId": "installation"},
            ),
            (zanshinsdk.ScanTargetAZION, ("token",), {"apiToken": "token"}),
            (
                zanshinsdk.ScanTargetAZURE_DEVOPS,
                ("id", "name"),
                {"accountId": "id", "accountName": "name"},
            ),
            (
                zanshinsdk.ScanTargetBITDEFENDER,
                ("company", "key"),
                {"companyId": "company", "apiKey": "key"},
            ),
            (
                zanshinsdk.ScanTargetCLOUDFLARE,
                ("organization",),
                {"organizationId": "organization"},
            ),
            (
                zanshinsdk.ScanTargetCROWDSTRIKE_FALCON,
                ("https://api.crowdstrike.com", "client", "secret"),
                {
                    "baseUrl": "https://api.crowdstrike.com",
                    "clientId": "client",
                    "clientSecret": "secret",
                },
            ),
            (
                zanshinsdk.ScanTargetDIGITAL_OCEAN,
                ("token",),
                {"accessToken": "token"},
            ),
            (
                zanshinsdk.ScanTargetIBM_CLOUD,
                ("resource",),
                {"resourceGroupId": "resource"},
            ),
            (
                zanshinsdk.ScanTargetJAMF_PRO,
                ("https://example.jamfcloud.com", "client", "secret"),
                {
                    "baseUrl": "https://example.jamfcloud.com",
                    "clientId": "client",
                    "clientSecret": "secret",
                },
            ),
            (
                zanshinsdk.ScanTargetJUMP_CLOUD,
                ("organization", "client", "secret"),
                {
                    "organizationId": "organization",
                    "clientId": "client",
                    "clientSecret": "secret",
                },
            ),
            (
                zanshinsdk.ScanTargetMONGODB_ATLAS,
                ("project",),
                {"projectId": "project"},
            ),
            (
                zanshinsdk.ScanTargetOKTA,
                ("https://example.okta.com", "client", "private-key"),
                {
                    "baseUrl": "https://example.okta.com",
                    "clientId": "client",
                    "privateKey": "private-key",
                },
            ),
            (
                zanshinsdk.ScanTargetSENTINEL_ONE,
                ("key", "https://example.sentinelone.net"),
                {"apiKey": "key", "environmentUrl": "https://example.sentinelone.net"},
            ),
            (
                zanshinsdk.ScanTargetSOPHOS,
                ("user@example.com", "password", "seed"),
                {
                    "email": "user@example.com",
                    "password": "password",
                    "totpSeed": "seed",
                },
            ),
            (zanshinsdk.ScanTargetTREND_MICRO, ("token",), {"apiToken": "token"}),
            (zanshinsdk.ScanTargetZOOM, (), {}),
        ]
        for credential_class, args, expected in samples:
            with self.subTest(kind=credential_class.__name__):
                credential = credential_class(*args)
                self.assertEqual(credential, expected)

    def test_validate_date_accepts_documented_forms_and_rejects_bad_values(self):
        today = datetime(2026, 10, 21)
        self.assertIs(validate_date(today), today)
        self.assertIsNone(validate_date(None))
        self.assertEqual(validate_date("2026-10-21"), today)
        self.assertEqual(
            validate_date("2026-10-21T01:02:03.000000Z"),
            datetime(2026, 10, 21, 1, 2, 3),
        )
        with self.assertRaisesRegex(ValueError, "required date"):
            validate_date(None, required=True)
        with self.assertRaisesRegex(ValueError, "not a valid date"):
            validate_date("yesterday")
        with self.assertRaisesRegex(TypeError, "not a valid date type"):
            validate_date(21)

    def test_alert_filter_preserves_body_and_serializes_every_filter(self):
        original = {"rules": ["old"]}
        result = validate_base_alert_filter(
            original,
            rules=["new"],
            states=zanshinsdk.AlertState.OPEN,
            severities=zanshinsdk.AlertSeverity.HIGH,
            search="database",
            lang=zanshinsdk.Language.EN_US,
            opened_at_start="2026-10-01",
            opened_at_end="2026-10-02",
            resolved_at_start="2026-10-03",
            resolved_at_end="2026-10-04",
            created_at_start="2026-10-05",
            created_at_end="2026-10-06",
            updated_at_start="2026-10-07",
            updated_at_end="2026-10-08",
            order=zanshinsdk.AlertOrder.SEVERITY,
            sort=zanshinsdk.SortOrder.DESC,
        )
        self.assertEqual(original, {"rules": ["old"]})
        self.assertEqual(result["rules"], ["new"])
        self.assertEqual(result["states"], ["OPEN"])
        self.assertEqual(result["severities"], ["HIGH"])
        self.assertEqual(result["lang"], "en-US")
        self.assertEqual(result["search"], "database")
        self.assertEqual(result["order"], "severity")
        self.assertEqual(result["sort"], "DESC")
        for name, day in [
            ("openedAtStart", "01"),
            ("openedAtEnd", "02"),
            ("resolvedAtStart", "03"),
            ("resolvedAtEnd", "04"),
            ("createdAtStart", "05"),
            ("createdAtEnd", "06"),
            ("updatedAtStart", "07"),
            ("updatedAtEnd", "08"),
        ]:
            with self.subTest(field=name):
                self.assertEqual(result[name], f"2026-10-{day}T00:00:00")
