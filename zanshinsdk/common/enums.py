from enum import Enum


class AlertState(str, Enum):
    OPEN = "OPEN"
    ACTIVE = "ACTIVE"
    IN_PROGRESS = "IN_PROGRESS"
    RISK_ACCEPTED = "RISK_ACCEPTED"
    MITIGATING_CONTROL = "MITIGATING_CONTROL"
    FALSE_POSITIVE = "FALSE_POSITIVE"
    CLOSED = "CLOSED"


class AlertSeverity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class ScanTargetKind(str, Enum):
    AWS = "AWS"
    AZION = "AZION"
    AZURE = "AZURE"
    AZURE_DEVOPS = "AZURE_DEVOPS"
    GCP = "GCP"
    BITBUCKET = "BITBUCKET"
    BITDEFENDER = "BITDEFENDER"
    CLOUDFLARE = "CLOUDFLARE"
    CROWDSTRIKE_FALCON = "CROWDSTRIKE_FALCON"
    DIGITAL_OCEAN = "DIGITAL_OCEAN"
    DOMAIN = "DOMAIN"
    GITHUB = "GITHUB"
    GITLAB = "GITLAB"
    GWORKSPACE = "GWORKSPACE"
    HUAWEI = "HUAWEI"
    IBM_CLOUD = "IBM_CLOUD"
    JAMF_PRO = "JAMF_PRO"
    JIRA = "JIRA"
    JUMP_CLOUD = "JUMP_CLOUD"
    MONGODB_ATLAS = "MONGODB_ATLAS"
    MS365 = "MS365"
    OKTA = "OKTA"
    ORACLE = "ORACLE"
    SALESFORCE = "SALESFORCE"
    SENTINEL_ONE = "SENTINEL_ONE"
    SLACK = "SLACK"
    SOPHOS = "SOPHOS"
    TREND_MICRO = "TREND_MICRO"
    ZENDESK = "ZENDESK"
    ZOOM = "ZOOM"


class ScanTargetGroupKind(str, Enum):
    ORACLE = "ORACLE"
    BITBUCKET = "BITBUCKET"
    GITLAB = "GITLAB"
    MONGODB_ATLAS = "MONGODB_ATLAS"
    CLOUDFLARE = "CLOUDFLARE"
    IBM_CLOUD = "IBM_CLOUD"
    AZURE_DEVOPS = "AZURE_DEVOPS"


class OAuthTargetKind(str, Enum):
    ZENDESK = "ZENDESK"
    GWORKSPACE = "GWORKSPACE"
    SLACK = "SLACK"
    BITBUCKET = "BITBUCKET"
    JIRA = "JIRA"
    GITLAB = "GITLAB"
    SALESFORCE = "SALESFORCE"


class AlertOrder(str, Enum):
    SCAN_TARGET_ID = "scanTargetId"
    RESOURCE = "resource"
    RULE = "rule"
    SEVERITY = "severity"
    STATE = "state"
    OPENED_AT = "openedAt"
    RESOLVED_AT = "resolvedAt"
    CREATED_AT = "createdAt"
    UPDATED_AT = "updatedAt"


class GroupedAlertOrder(str, Enum):
    SEVERITY = "severity"
    RULE = "rule"
    TOTAL = "total"


class SortOrder(str, Enum):
    ASC = "ASC"
    DESC = "DESC"


class Frequency(Enum):
    SIX_HOURS = "6h"
    TWELVE_HOURS = "12h"
    DAILY = "1d"
    WEEKLY = "7d"


class TimeOfDay(Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    EVENING = "EVENING"
    NIGHT = "NIGHT"


class Day(Enum):
    SUNDAY = "SUNDAY"
    MONDAY = "MONDAY"
    TUESDAY = "TUESDAY"
    WEDNESDAY = "WEDNESDAY"
    THURSDAY = "THURSDAY"
    FRIDAY = "FRIDAY"
    SATURDAY = "SATURDAY"


class Role(str, Enum):
    ADMIN = "ADMIN"


class Language(str, Enum):
    PT_BR = "pt-BR"
    EN_US = "en-US"


# Backward-compatible aliases for the original public names.
AlertsOrderOpts = AlertOrder
GroupedAlertOrderOpts = GroupedAlertOrder
SortOpts = SortOrder
Roles = Role
Languages = Language
