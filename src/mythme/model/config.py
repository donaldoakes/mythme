from typing import Optional
from dataclasses import dataclass


@dataclass
class DbConnectConfig:
    host: str
    port: int
    username: str
    password: str
    database: str


@dataclass
class MythtvConfig:
    api_base: str
    categories: dict[str, str]
    storage_groups: dict[str, list[str]]


@dataclass
class OakesvilleConfig:
    backup_dir: str


@dataclass
class RecommenderConfig:
    system_prompt: str
    context_enabled: bool = False


@dataclass
class ChatConfig:
    anthropic_version: str
    bedrock_models: dict[str, str]
    mythme_models: dict[str, str]
    max_tokens: int
    recommender: RecommenderConfig


@dataclass
class DailyVidConfig:
    psv_file: str


@dataclass
class MythmeConfig:
    mythme_dir: str
    database: DbConnectConfig
    mythtv: MythtvConfig
    oakesville: OakesvilleConfig
    chat: ChatConfig
    dailyvid: Optional[DailyVidConfig] = None
