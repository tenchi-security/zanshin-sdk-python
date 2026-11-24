# Install and Authenticate

The SDK supports Python 3.10 and newer. Install it in a virtual environment so its dependencies do not affect other projects:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install zanshinsdk
```

On Windows, activate with `.venv\Scripts\activate.bat` in Command Prompt or `.venv\Scripts\Activate.ps1` in PowerShell.

Create an API key in the [Zanshin portal](https://zanshin.tenchisecurity.com/my-profile). Keep the key outside your source code and set it in your shell:

```sh
export ZANSHIN_API_KEY="<your-api-key>"
```

The following read-only program verifies access and lists your organizations:

```python
from zanshinsdk import Client

with Client(profile=None) as client:
    print(client.get_me())
    for organization in client.iter_organizations():
        print(organization["id"], organization.get("name"))
```

`profile=None` makes this first run use the environment key without reading a local config file. `Client` is synchronous. Use `with Client()` for scripts or call `client.close()` when a longer-lived process no longer needs it. The iterator makes API requests as you consume it; responses are plain dictionaries.

## Configuration

For each setting, constructor arguments take precedence over environment variables, which take precedence over the selected profile in `~/.tenchi/config`. `Client()` selects the `default` profile. If you only want constructor arguments and environment variables, use `Client(profile=None)`.

| Setting | Constructor argument | Environment variable | Config file key |
| --- | --- | --- | --- |
| API key | `api_key` | `ZANSHIN_API_KEY` | `api_key` |
| API URL | `api_url` | `ZANSHIN_API_URL` | `api_url` |
| User agent prefix | `user_agent` | `ZANSHIN_USER_AGENT` | `user_agent` |
| Proxy | `proxy_url` | `HTTPS_PROXY` or `HTTP_PROXY` | `proxy_url` |

The API URL defaults to `https://api.zanshin.tenchisecurity.com`. `HTTPS_PROXY` takes precedence over `HTTP_PROXY`. TLS verification is enabled by default. Do not disable it to work around certificate or proxy problems.

For example, a named profile can hold a non-production endpoint and API key. Unset `ZANSHIN_API_KEY` and `ZANSHIN_API_URL` first; environment values override the profile:

```ini
[sandbox]
api_key = <sandbox-api-key>
api_url = https://api.example.test
```

```python
from zanshinsdk import Client

with Client(profile="sandbox") as client:
    print(client.get_me())
```

Protect `~/.tenchi/config` because it contains secrets. Do not commit it. You can also pass `api_key`, `api_url`, `user_agent`, and `proxy_url` directly to `Client`; environment variables and the config file are useful when the same script runs in different environments.

## Next Steps

Try the [common workflows](workflows.md), see [scan-target credential helpers](scan-targets.md), or look up a method in the [API reference](reference.md).
