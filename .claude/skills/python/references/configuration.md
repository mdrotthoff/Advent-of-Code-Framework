# Configuration

## Principles

1. **Externalize**: environment-specific values (hosts, credentials, flags) come
   from the environment or a config file, never from code.
2. **Typed**: parse once into a typed object; do not scatter `os.getenv`.
3. **Fail fast**: a missing required value stops startup with a clear message.
4. **Sensible defaults**: local development works with few settings; production
   must set the dangerous ones explicitly.
5. **Secrets stay secret**: never committed, never logged.

## Standard library

```python
import os
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str
    debug: bool = False
    timeout_seconds: float = 10.0

def load_settings(env: Mapping[str, str] = os.environ) -> Settings:
    try:
        url = env["APP_DATABASE_URL"]
    except KeyError as err:
        raise ConfigError("APP_DATABASE_URL is required") from err
    return Settings(
        database_url=url,
        debug=env.get("APP_DEBUG", "0") in {"1", "true", "yes"},
        timeout_seconds=float(env.get("APP_TIMEOUT_SECONDS", "10")),
    )
```

Passing `env` as a parameter makes the loader testable without touching the real
environment. `tomllib` (3.11+) reads TOML files; keep the file path configurable.
With Pydantic, use pydantic-settings instead (see `pydantic.md`).

## Layers of configuration (lowest to highest priority)

1. Defaults in code.
2. Config file (TOML/YAML), versioned if it holds no secrets.
3. `.env` file for local development (gitignored).
4. Environment variables.
5. Command-line arguments.

Document the order. Keep one place that merges them.

## Naming

Namespace variables with the application: `APP_DB_HOST`, `APP_REDIS_URL`,
`APP_FEATURE_NEW_CHECKOUT`. Group related keys by prefix. Use one clear type per
variable and document each in the README (name, type, default, required).

## Secrets

- Never commit secrets or `.env`; commit a `.env.example` with placeholders.
- Prefer a secret manager or mounted files (`secrets_dir`) in production.
- Wrap secrets in a type that masks its repr (`SecretStr`), and unwrap only at use.
- Rotate on exposure; never print settings objects wholesale.

## Access

Create the settings object at startup and pass it (or the parts needed) into
constructors. Avoid module-level globals that read the environment at import
time; they make tests order-dependent. If a cached accessor is used
(`@functools.cache def get_settings()`), tests clear it.

## Feature flags

Boolean settings with a documented default and an owner; remove them when the
rollout ends.
