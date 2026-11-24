[![Coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/wiki/tenchi-security/zanshin-sdk-python/python-coverage-comment-action-badge.json)](https://github.com/tenchi-security/zanshin-sdk-python/actions)
[![PyPI version](https://img.shields.io/pypi/v/zanshinsdk.svg)](https://pypi.org/project/zanshinsdk/)
[![Python versions](https://img.shields.io/pypi/pyversions/zanshinsdk.svg)](https://pypi.org/project/zanshinsdk/)

# Zanshin Python SDK

Use Python to work with the [Zanshin API](https://api.zanshin.tenchisecurity.com/) from Tenchi Security. Most methods decode JSON responses into Python dictionaries, and `iter_*` methods handle pagination.

## Quickstart

Requires Python 3.10 or newer. In a project virtual environment, install the published package:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install zanshinsdk
```

Create an API key in the [Zanshin portal](https://zanshin.tenchisecurity.com/my-profile) and set it in your shell. Keep it out of source files and version control.

```sh
export ZANSHIN_API_KEY="<your-api-key>"
```

Then run this read-only example:

```python
from zanshinsdk import Client

with Client(profile=None) as client:
    print(client.get_me())
    for organization in client.iter_organizations():
        print(organization["id"], organization.get("name"))
```

`profile=None` makes this first run use the environment key without reading a local config file. The `with` block closes the underlying HTTP connection pool. For a long-lived client, call `client.close()` when finished.

## Learn More

- [Installation and authentication](https://github.com/tenchi-security/zanshin-sdk-python/blob/main/docs/how-to-start.md)
- [Common workflows, pagination, and errors](https://github.com/tenchi-security/zanshin-sdk-python/blob/main/docs/workflows.md)
- [Scan targets and credentials](https://github.com/tenchi-security/zanshin-sdk-python/blob/main/docs/scan-targets.md)
- [API reference](https://github.com/tenchi-security/zanshin-sdk-python/blob/main/docs/reference.md)

The client uses [HTTPX exceptions](https://www.python-httpx.org/exceptions/): non-success HTTP responses raise `httpx.HTTPStatusError`, and transport failures raise `httpx.RequestError`. See the workflows guide for an example of handling both.

`boto3` is included in the current package dependencies. The `with_boto3` extra mentioned in older instructions is not defined; install with `python -m pip install zanshinsdk`. AWS CloudFormation onboarding additionally requires an AWS profile with appropriate permissions. Creating other scan target kinds does not require that onboarding method.

## Development

See [CONTRIBUTING.md](https://github.com/tenchi-security/zanshin-sdk-python/blob/main/CONTRIBUTING.md) for setup, tests, and documentation checks. Tests use local fixtures and do not require a Zanshin API key.

## Support

For Zanshin service, API, or SDK questions, contact support {at} tenchisecurity {dot} com or use the support widget in the [Zanshin portal](https://zanshin.tenchisecurity.com/).
