import unittest
from unittest.mock import Mock, patch

import zanshinsdk


class TestClientOnboarding(unittest.TestCase):
    def setUp(self):
        with patch.dict("zanshinsdk.client.environ", {}, clear=True):
            self.client = zanshinsdk.Client(
                profile=None, api_key="test", api_url="https://api.example.test"
            )
        self.organization_id = "822f4225-43e9-4922-b6b8-8b0620bdb1e3"
        self.scan_target_id = "14f79567-6b68-4e3a-b2f2-4f1383546251"

    def tearDown(self):
        self.client._client.close()

    def test_invalid_kind_is_rejected_before_aws_calls(self):
        with self.assertRaises(TypeError):
            self.client.onboard_scan_target(
                "us-east-1",
                self.organization_id,
                123,
                "test",
                zanshinsdk.ScanTargetAWS("123456789012"),
            )

    def test_missing_boto3_is_reported(self):
        with patch("zanshinsdk._client.onboarding.find_spec", return_value=None):
            with self.assertRaisesRegex(ImportError, "boto3 not present"):
                self.client._check_boto3_installation()

    def test_short_name_and_pending_stack_are_handled(self):
        session = Mock()
        cloudformation = Mock()
        self.client._check_boto3_installation = Mock(return_value=Mock())
        self.client._check_aws_credentials_are_valid = Mock()
        self.client.create_organization_scan_target = Mock(
            return_value={"id": self.scan_target_id}
        )
        self.client._deploy_cloudformation_zanshin_service_role = Mock(
            return_value=cloudformation
        )
        self.client._get_cloudformation_stack_status = Mock(
            side_effect=[
                {"StackStatus": "CREATE_IN_PROGRESS"},
                {"StackStatus": "CREATE_COMPLETE"},
            ]
        )
        self.client.check_organization_scan_target = Mock()
        self.client.start_organization_scan_target_scan = Mock()
        self.client.get_organization_scan_target = Mock(
            return_value={"id": self.scan_target_id}
        )

        with patch("zanshinsdk._client.onboarding.time.sleep") as sleep:
            result = self.client.onboard_scan_target(
                "us-east-1",
                self.organization_id,
                " AWS ",
                "ab",
                zanshinsdk.ScanTargetAWS("123456789012"),
                boto3_session=session,
            )

        self.assertEqual(result, {"id": self.scan_target_id})
        self.assertEqual(
            self.client.create_organization_scan_target.call_args.args[2],
            "ab_123456789012",
        )
        sleep.assert_called_once_with(10)
        self.client.start_organization_scan_target_scan.assert_called_once_with(
            organization_id=self.organization_id,
            scan_target_id=self.scan_target_id,
            force=True,
        )

    def test_stack_timeout_is_reported_without_waiting(self):
        self.client._check_boto3_installation = Mock(return_value=Mock())
        self.client._check_aws_credentials_are_valid = Mock()
        self.client.create_organization_scan_target = Mock(
            return_value={"id": self.scan_target_id}
        )
        self.client._deploy_cloudformation_zanshin_service_role = Mock(
            return_value=Mock()
        )
        self.client._get_cloudformation_stack_status = Mock(
            return_value={"StackStatus": "CREATE_IN_PROGRESS"}
        )

        with patch("zanshinsdk._client.onboarding.time.sleep") as sleep, patch("builtins.print"):
            with self.assertRaisesRegex(ValueError, "Failed to confirm"):
                self.client.onboard_scan_target(
                    "us-east-1",
                    self.organization_id,
                    "AWS",
                    "test",
                    zanshinsdk.ScanTargetAWS("123456789012"),
                    boto3_session=Mock(),
                )

        self.assertEqual(sleep.call_count, 10)
        self.assertEqual(self.client._get_cloudformation_stack_status.call_count, 11)

    def test_existing_cloudformation_stack_is_reused(self):
        cloudformation = Mock()
        session = Mock()
        session.client.return_value = cloudformation
        self.assertIs(
            self.client._deploy_cloudformation_zanshin_service_role(
                session, "us-east-1", self.scan_target_id, "test-stack"
            ),
            cloudformation,
        )
        cloudformation.create_stack.assert_not_called()

    def test_cloudformation_creation_error_is_propagated(self):
        class ClientError(Exception):
            pass

        cloudformation = Mock()
        cloudformation.exceptions.ClientError = ClientError
        cloudformation.describe_stacks.side_effect = ClientError("Stack does not exist")
        cloudformation.create_stack.side_effect = RuntimeError("creation failed")
        session = Mock()
        session.client.return_value = cloudformation

        with self.assertRaisesRegex(RuntimeError, "creation failed"):
            self.client._deploy_cloudformation_zanshin_service_role(
                session, "us-east-1", self.scan_target_id, "test-stack"
            )

    def test_unexpected_cloudformation_error_is_propagated(self):
        class ClientError(Exception):
            pass

        cloudformation = Mock()
        cloudformation.exceptions.ClientError = ClientError
        cloudformation.describe_stacks.side_effect = ClientError("Access denied")
        session = Mock()
        session.client.return_value = cloudformation

        with self.assertRaisesRegex(ClientError, "Access denied"):
            self.client._deploy_cloudformation_zanshin_service_role(
                session, "us-east-1", self.scan_target_id, "test-stack"
            )
