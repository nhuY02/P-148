import secrets
from datetime import date
from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class CostAssumptions(BaseModel):
    """Validated, explicit inputs used by cost and installment calculations."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, frozen=True)

    electricity_vnd_kwh: float = Field(gt=0)
    gasoline_vnd_liter: float = Field(gt=0)
    gasoline_liter_per_100km: float = Field(gt=0)
    gasoline_compare_km_per_month: int = Field(gt=0)
    installments_down_payment_pct: float = Field(ge=0, lt=1)
    installments_months: int = Field(ge=1)
    installments_apr: float = Field(ge=0)
    source_reference: str = Field(min_length=1, max_length=300)
    effective_date: date


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", populate_by_name=True, env_ignore_empty=True, str_strip_whitespace=True
    )
    app_env: Literal["development", "production", "test"] = Field("production", validation_alias="APP_ENV")
    langfuse_enabled: bool = Field(False, validation_alias="LANGFUSE_ENABLED")
    langfuse_public_key: str = Field("", repr=False, validation_alias="LANGFUSE_PUBLIC_KEY")
    langfuse_secret_key: str = Field("", repr=False, validation_alias="LANGFUSE_SECRET_KEY")
    langfuse_base_url: str = Field("https://cloud.langfuse.com", validation_alias="LANGFUSE_BASE_URL")
    agent_runtime: Literal["legacy", "native"] = Field("legacy", validation_alias="AGENT_RUNTIME")
    native_faq_enabled: bool = Field(True, validation_alias="NATIVE_FAQ_ENABLED")
    native_window_quota_enabled: bool = Field(True, validation_alias="NATIVE_WINDOW_QUOTA_ENABLED")
    native_quota_window_seconds: int = Field(14400, ge=60, le=604800, validation_alias="NATIVE_QUOTA_WINDOW_SECONDS")
    native_account_calls_per_window: int = Field(120, ge=2, validation_alias="NATIVE_ACCOUNT_CALLS_PER_WINDOW")
    native_global_calls_per_window: int = Field(12000, ge=2, validation_alias="NATIVE_GLOBAL_CALLS_PER_WINDOW")
    native_global_cost_per_window_usd: float | None = Field(None, gt=0, validation_alias="NATIVE_GLOBAL_COST_PER_WINDOW_USD")
    agent_max_rounds: int = Field(6, ge=1, le=20, validation_alias="AGENT_MAX_ROUNDS")
    agent_turn_timeout: float = Field(90, gt=0, le=300, validation_alias="AGENT_TURN_TIMEOUT")
    agent_tool_timeout: float = Field(15, gt=0, le=60, validation_alias="AGENT_TOOL_TIMEOUT")
    agent_model_max_retries: int = Field(2, ge=0, le=3, validation_alias="AGENT_MODEL_MAX_RETRIES")
    agent_retry_initial_delay: float = Field(0.25, gt=0, le=2, validation_alias="AGENT_RETRY_INITIAL_DELAY")
    agent_retry_max_delay: float = Field(2, gt=0, le=10, validation_alias="AGENT_RETRY_MAX_DELAY")
    agent_output_chars: int = Field(30000, ge=1000, le=100000, validation_alias="AGENT_OUTPUT_CHARS")
    intent_model: str = Field("gpt-6-luna", validation_alias="INTENT_MODEL")
    typesafe_api_key: str = Field("", validation_alias="TYPESAFE_API_KEY")
    typesafe_api_url: str = Field("https://openrouter.ai", validation_alias="TYPESAFE_API_URL")
    typesafe_model_name: str = Field("typesafe/jev-router", validation_alias="TYPESAFE_MODEL_NAME")
    typesafe_timeout_seconds: float = Field(12, gt=0, le=120, validation_alias="TYPESAFE_TIMEOUT_SECONDS")
    executor_model: str = Field("gpt-6-luna", validation_alias="EXECUTOR_MODEL")
    intent_confidence_min: float = Field(0.6, ge=0, le=1, validation_alias="INTENT_CONFIDENCE_MIN")
    max_cost_per_conversation_usd: float = Field(0.25, gt=0, validation_alias="MAX_COST_PER_CONVERSATION_USD")
    max_model_calls_per_conversation: int = Field(20, ge=1, le=500, validation_alias="MAX_MODEL_CALLS_PER_CONVERSATION")
    max_tool_steps: int = Field(5, ge=1, le=20, validation_alias="MAX_TOOL_STEPS")
    llm_timeout_seconds: float = Field(25, gt=0, le=120, validation_alias="LLM_TIMEOUT_SECONDS")
    llm_max_output_tokens: int = Field(1200, ge=1, le=8000, validation_alias="LLM_MAX_OUTPUT_TOKENS")
    llm_max_retries: int = Field(1, ge=0, le=1, validation_alias="LLM_MAX_RETRIES")
    rate_limit_requests: int = Field(120, ge=1, le=10000, validation_alias="RATE_LIMIT_REQUESTS")
    rate_limit_window_seconds: int = Field(60, ge=1, le=3600, validation_alias="RATE_LIMIT_WINDOW_SECONDS")
    login_captcha_enabled: bool = Field(False, validation_alias="LOGIN_CAPTCHA_ENABLED")
    turnstile_site_key: str = Field("", max_length=100, validation_alias="TURNSTILE_SITE_KEY")
    turnstile_secret_key: str = Field("", repr=False, validation_alias="TURNSTILE_SECRET_KEY")
    turnstile_allowed_hostnames: list[str] = Field(default_factory=list, validation_alias="TURNSTILE_ALLOWED_HOSTNAMES")
    max_history_turns: int = Field(10, ge=1, le=50, validation_alias="HISTORY_TURNS")
    max_turns_per_session: int = Field(50, ge=1, le=500, validation_alias="MAX_TURNS_PER_SESSION")
    max_message_chars: int = Field(5000, ge=100, le=20000, validation_alias="MAX_MESSAGE_CHARS")
    openai_api_key: str = Field("", validation_alias="OPENAI_API_KEY")
    openai_base_url: str = Field("", validation_alias="OPENAI_BASE_URL")
    staff_api_key: str = Field("", validation_alias="STAFF_API_KEY")
    jwt_secret_key: str = Field("", validation_alias="JWT_SECRET_KEY")
    customer_idle_timeout_seconds: int = Field(1800, ge=60, le=86400, validation_alias="CUSTOMER_IDLE_TIMEOUT_SECONDS")
    staff_idle_timeout_seconds: int = Field(900, ge=60, le=86400, validation_alias="STAFF_IDLE_TIMEOUT_SECONDS")
    admin_idle_timeout_seconds: int = Field(900, ge=60, le=86400, validation_alias="ADMIN_IDLE_TIMEOUT_SECONDS")
    database_url: str = Field("sqlite:///./data/intent_pipeline.db", validation_alias="DATABASE_URL")
    electricity_vnd_kwh: float | None = Field(None, gt=0, validation_alias="ELECTRICITY_VND_KWH")
    gasoline_vnd_liter: float | None = Field(None, gt=0, validation_alias="GASOLINE_VND_LITER")
    gasoline_liter_per_100km: float | None = Field(None, gt=0, validation_alias="GASOLINE_LITER_PER_100KM")
    gasoline_compare_km_per_month: int | None = Field(None, gt=0, le=10000, validation_alias="GASOLINE_COMPARE_KM_PER_MONTH")
    best_selling_model: str = Field("", validation_alias="BEST_SELLING_MODEL")
    showroom_directory_url: str = Field(
        "https://vinfastauto.com/vn_vi/he-thong-showroom-dai-ly",
        pattern=r"^https://(?:[a-z0-9-]+\.)*vinfastauto\.com/",
        validation_alias="SHOWROOM_DIRECTORY_URL",
    )
    intent_input_cost_per_million: float | None = Field(None, ge=0, validation_alias="INTENT_INPUT_COST_PER_MILLION")
    intent_output_cost_per_million: float | None = Field(None, ge=0, validation_alias="INTENT_OUTPUT_COST_PER_MILLION")
    executor_input_cost_per_million: float | None = Field(None, ge=0, validation_alias="EXECUTOR_INPUT_COST_PER_MILLION")
    executor_output_cost_per_million: float | None = Field(None, ge=0, validation_alias="EXECUTOR_OUTPUT_COST_PER_MILLION")
    installments_down_payment_pct: float | None = Field(None, ge=0, lt=1, validation_alias="INSTALLMENTS_DOWN_PAYMENT_PCT")
    installments_months: int | None = Field(None, ge=1, le=120, validation_alias="INSTALLMENTS_MONTHS")
    installments_apr: float | None = Field(None, ge=0, validation_alias="INSTALLMENTS_APR")
    calculation_assumptions_source: str | None = Field(
        None, min_length=1, max_length=300, validation_alias="CALCULATION_ASSUMPTIONS_SOURCE"
    )
    calculation_assumptions_effective_date: date | None = Field(
        None, validation_alias="CALCULATION_ASSUMPTIONS_EFFECTIVE_DATE"
    )

    @property
    def cost_assumptions(self) -> CostAssumptions | None:
        """Return assumptions only when every required business input is configured."""
        values = (
            self.electricity_vnd_kwh,
            self.gasoline_vnd_liter,
            self.gasoline_liter_per_100km,
            self.gasoline_compare_km_per_month,
            self.installments_down_payment_pct,
            self.installments_months,
            self.installments_apr,
            self.calculation_assumptions_source,
            self.calculation_assumptions_effective_date,
        )
        if any(value is None for value in values):
            return None
        return CostAssumptions(
            electricity_vnd_kwh=self.electricity_vnd_kwh,
            gasoline_vnd_liter=self.gasoline_vnd_liter,
            gasoline_liter_per_100km=self.gasoline_liter_per_100km,
            gasoline_compare_km_per_month=self.gasoline_compare_km_per_month,
            installments_down_payment_pct=self.installments_down_payment_pct,
            installments_months=self.installments_months,
            installments_apr=self.installments_apr,
            source_reference=self.calculation_assumptions_source,
            effective_date=self.calculation_assumptions_effective_date,
        )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    # Local guest sessions need a signing key even when a developer has not
    # configured the production JWT issuer. The key is process-local and is
    # never accepted as a production configuration.
    if settings.app_env == "development" and not settings.jwt_secret_key:
        settings.jwt_secret_key = secrets.token_urlsafe(48)
    return settings
