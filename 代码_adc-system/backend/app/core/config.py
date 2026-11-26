# -*- coding: utf-8 -*-
"""全局配置：数据库与 JWT。"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # 数据库
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_NAME: str = "adc_dental"

    # 认证
    SECRET_KEY: str = "adc-dental-dev-secret-change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # 业务
    DEFAULT_CLINIC: str = "C01"


settings = Settings()
