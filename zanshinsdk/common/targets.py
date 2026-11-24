class ScanTargetAWS(dict):
    def __init__(self, account):
        dict.__init__(self, account=account)


class ScanTargetAZURE(dict):
    def __init__(self, application_id, subscription_id, directory_id, secret):
        dict.__init__(
            self,
            applicationId=application_id,
            subscriptionId=subscription_id,
            directoryId=directory_id,
            secret=secret,
        )


class ScanTargetGCP(dict):
    def __init__(self, project_id):
        dict.__init__(self, projectId=project_id)


class ScanTargetHUAWEI(dict):
    def __init__(self, account_id):
        dict.__init__(self, accountId=account_id)


class ScanTargetDOMAIN(dict):
    def __init__(self, domain):
        dict.__init__(self, domain=domain)


class ScanTargetORACLE(dict):
    def __init__(
        self, compartment_id, region, tenancy_id, user_id, key_fingerprint, key_value
    ):
        dict.__init__(
            self,
            compartmentId=compartment_id,
            region=region,
            tenancyId=tenancy_id,
            userId=user_id,
            keyFingerprint=key_fingerprint,
            keyValue=key_value,
        )


class ScanTargetGroupCredentialListORACLE(dict):
    def __init__(self, region, tenancy_id, user_id, key_fingerprint):
        dict.__init__(
            self,
            region=region,
            tenancyId=tenancy_id,
            userId=user_id,
            keyFingerprint=key_fingerprint,
        )


class ScanTargetZENDESK(dict):
    def __init__(self, instance_url):
        dict.__init__(self, instanceUrl=instance_url)


class ScanTargetGWORKSPACE(dict):
    def __init__(self):
        dict.__init__(self)


class ScanTargetSLACK(dict):
    def __init__(self):
        dict.__init__(self)


class ScanTargetBITBUCKET(dict):
    def __init__(self, workspace_id):
        dict.__init__(self, workspaceId=workspace_id)


class ScanTargetJIRA(dict):
    def __init__(self, jira_url):
        dict.__init__(self, jiraUrl=jira_url)


class ScanTargetGITLAB(dict):
    def __init__(self, group_id):
        dict.__init__(self, groupId=group_id)


class ScanTargetSALESFORCE(dict):
    def __init__(self, custom_url=None):
        dict.__init__(
            self, **({"customUrl": custom_url} if custom_url is not None else {})
        )


class ScanTargetMS365(dict):
    def __init__(self, application_id, tenant_id, secret):
        dict.__init__(
            self,
            applicationId=application_id,
            tenantId=tenant_id,
            secret=secret,
        )


class ScanTargetGITHUB(dict):
    def __init__(self, organization_name, installation_id):
        dict.__init__(
            self, organizationName=organization_name, installationId=installation_id
        )


class ScanTargetAZION(dict):
    def __init__(self, api_token):
        dict.__init__(self, apiToken=api_token)


class ScanTargetAZURE_DEVOPS(dict):
    def __init__(self, account_id, account_name):
        dict.__init__(self, accountId=account_id, accountName=account_name)


class ScanTargetBITDEFENDER(dict):
    def __init__(self, company_id, api_key):
        dict.__init__(self, companyId=company_id, apiKey=api_key)


class ScanTargetCLOUDFLARE(dict):
    def __init__(self, organization_id):
        dict.__init__(self, organizationId=organization_id)


class ScanTargetCROWDSTRIKE_FALCON(dict):
    def __init__(self, base_url, client_id, client_secret):
        dict.__init__(
            self, baseUrl=base_url, clientId=client_id, clientSecret=client_secret
        )


class ScanTargetDIGITAL_OCEAN(dict):
    def __init__(self, access_token):
        dict.__init__(self, accessToken=access_token)


class ScanTargetIBM_CLOUD(dict):
    def __init__(self, resource_group_id):
        dict.__init__(self, resourceGroupId=resource_group_id)


class ScanTargetJAMF_PRO(dict):
    def __init__(self, base_url, client_id, client_secret):
        dict.__init__(
            self, baseUrl=base_url, clientId=client_id, clientSecret=client_secret
        )


class ScanTargetJUMP_CLOUD(dict):
    def __init__(self, organization_id, client_id, client_secret):
        dict.__init__(
            self,
            organizationId=organization_id,
            clientId=client_id,
            clientSecret=client_secret,
        )


class ScanTargetMONGODB_ATLAS(dict):
    def __init__(self, project_id):
        dict.__init__(self, projectId=project_id)


class ScanTargetOKTA(dict):
    def __init__(self, base_url, client_id, private_key):
        dict.__init__(
            self, baseUrl=base_url, clientId=client_id, privateKey=private_key
        )


class ScanTargetSENTINEL_ONE(dict):
    def __init__(self, api_key, environment_url):
        dict.__init__(self, apiKey=api_key, environmentUrl=environment_url)


class ScanTargetSOPHOS(dict):
    def __init__(self, email, password, totp_seed):
        dict.__init__(self, email=email, password=password, totpSeed=totp_seed)


class ScanTargetTREND_MICRO(dict):
    def __init__(self, api_token):
        dict.__init__(self, apiToken=api_token)


class ScanTargetZOOM(dict):
    def __init__(self):
        dict.__init__(self)
