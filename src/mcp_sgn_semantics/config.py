"""Configuration settings for the MCP Cordra server."""

from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class SemanticsConfig(BaseSettings):
    """Configuration for connecting to Semantics SGN."""

    model_config = SettingsConfigDict(
        env_prefix="SEMANTICS_",
        case_sensitive=False,
    )

    base_url: str = Field(
        default="https://semantics.senckenberg.de/sparql-endpoint",
        description="Base URL of the Semantics Senckenberg sparql endpoint",
    )
    host: str = Field(
        default="0.0.0.0",
        description="The host under which the MCP server runs when deployed as http run_mode",
    )
    run_mode: Literal["stdio", "http"] | None = Field(
        default="stdio", description="Run mode for the MCP client"
    )
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)",
        validation_alias="LOGLEVEL",
    )

    @field_validator("log_level", mode="before")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate that log_level is a standard logging level."""
        level_str = str(v).upper().strip()
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}

        if level_str not in valid_levels:
            raise ValueError(
                f"Invalid log level '{v}'. Must be one of: {', '.join(valid_levels)}"
            )
        return level_str
