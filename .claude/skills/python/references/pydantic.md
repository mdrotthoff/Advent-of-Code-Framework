# Pydantic (v2)

Use Pydantic when data arrives from outside the process (JSON, forms, files,
environment, third-party APIs) and needs parsing plus structured errors. Use a
plain `@dataclass(frozen=True, slots=True)` for trusted internal values and
when the project does not depend on Pydantic. Do not validate twice: validate at
the boundary, then pass the model or a domain type inward.

## Models

```python
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class CreateUser(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    email: EmailStr
    name: str = Field(min_length=1, max_length=100)
    age: int = Field(ge=0, le=150)
    tags: list[str] = Field(default_factory=list)   # never a mutable literal default
```

- `extra="forbid"` rejects unknown keys (catches typos); `frozen=True` makes the model immutable and hashable.
- Use `Field` for constraints, aliases (`alias="userName"`), and descriptions.
- Use `Annotated[int, Field(gt=0)]` aliases to reuse a constraint.
- Strict mode (`ConfigDict(strict=True)` or `StrictInt`) disables coercion such as `"1"` to `1`; default lax mode coerces.
- Prefer `X | None = None` for optional fields; required-but-nullable is `X | None` with no default.
- Discriminated unions: `Field(discriminator="kind")` for tagged variants.

## Parsing and dumping

```python
user = CreateUser.model_validate(payload)            # from a dict
user = CreateUser.model_validate_json(text)          # from JSON text (fast)
data = user.model_dump(exclude_none=True)            # to a dict
text = user.model_dump_json()
schema = CreateUser.model_json_schema()
```

`TypeAdapter(list[CreateUser]).validate_python(rows)` validates types that are
not models. Use `model_copy(update={...})` to derive a changed frozen model.

## Validators

```python
from pydantic import field_validator, model_validator

class Range(BaseModel):
    low: int
    high: int

    @field_validator("low", "high")
    @classmethod
    def non_negative(cls, value: int) -> int:
        if value < 0:
            raise ValueError("must be non-negative")
        return value

    @model_validator(mode="after")
    def ordered(self) -> "Range":
        if self.low > self.high:
            raise ValueError("low must not exceed high")
        return self
```

Raise `ValueError` (or `AssertionError`) inside validators; Pydantic wraps it.
Use `mode="before"` to normalize raw input. Keep validators pure and cheap.

## Handling errors

```python
from pydantic import ValidationError

try:
    user = CreateUser.model_validate(payload)
except ValidationError as err:
    problems = [(".".join(map(str, e["loc"])), e["msg"]) for e in err.errors()]
    raise BadRequestError(problems) from err
```

`err.errors()` gives location, message and type per field. Map to your domain
or HTTP error at the boundary; do not leak the library exception inward. Never
echo secret values from `err.errors()` (the `input` key holds them); use
`err.errors(include_input=False)` where the input may be sensitive.

## Settings (pydantic-settings)

```python
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="APP_", env_file=".env", env_nested_delimiter="__",
        extra="ignore", secrets_dir=None,
    )
    database_url: str
    debug: bool = False
    api_key: SecretStr

settings = Settings()        # reads env, then .env; fails at startup if required is missing
settings.api_key.get_secret_value()
```

- Required fields without defaults make a missing variable fail at startup.
- `SecretStr` / `SecretBytes` print as `**********`; unwrap only at the call site.
- Namespace variables with `env_prefix`; nest with `env_nested_delimiter`.
- Create one instance at startup (or a cached `get_settings()`); inject it rather than importing a global in tests.
- Keep `.env` out of version control; use `secrets_dir` for mounted secrets.

## Pitfalls

- v1 names (`validator`, `parse_obj`, `.dict()`, `class Config`) are deprecated; use v2 (`field_validator`, `model_validate`, `model_dump`, `model_config`).
- Models are not free: avoid validating in hot loops; use `model_construct` only for trusted data.
- Do not subclass models to share behaviour; compose.
- With deferred annotations (`from __future__ import annotations`) names used in
  field types must be importable at runtime; do not hide them under `TYPE_CHECKING`.
- Type checkers may need the Pydantic plugin or settings for dynamic features
  (mypy plugin; pyright and others read the dataclass-transform metadata).
- Serialization of `datetime`, `Decimal`, `UUID` follows documented defaults; pin formats with serializers when an API contract depends on them.
