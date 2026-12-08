import os
import socket
from pathlib import Path
from typing import Any, Optional
import xml.etree.ElementTree as ET  # nosec B405 > python 3.6
import mariadb
from dotenv import load_dotenv
from yaml import safe_load
from mythme.model.config import (
    ChatConfig,
    DailyVidConfig,
    DbConnectConfig,
    MythmeConfig,
    MythtvConfig,
    OakesvilleConfig,
    RecommenderConfig,
)
from mythme.model.setting import Setting
from mythme.utils.log import logger

load_dotenv()


def required(name: str, dict: dict[str, Any], default: Optional[str] = None) -> Any:
    if name not in dict:
        if default is not None:
            return default
        raise ValueError(f"Required key {name} not found in config")
    return dict[name]


def to_setting(row: dict) -> Setting:
    return Setting(name=row["value"], value=row["data"], host=row["hostname"])


def load_config() -> MythmeConfig:
    mythme_dir = Path(os.getenv("MYTHME_DIR", "~/.mythme")).expanduser()
    os.makedirs(mythme_dir, exist_ok=True)
    logger.info(f"Using mythme directory: {mythme_dir}")

    cfg: dict[str, Any] = {}
    yaml_file = f"{mythme_dir}/mythme.yaml"
    if not Path(yaml_file).is_file():
        yaml_file = f"{mythme_dir}/mythme.yml"

    if Path(yaml_file).is_file():
        logger.info(f"Loading mythme config from file: {yaml_file}")
        with open(yaml_file, "r") as f:
            cfg = safe_load(f.read()) or {}

    db_config: Optional[DbConnectConfig] = None
    if "database" in cfg:
        database = cfg["database"]
        db_config = DbConnectConfig(
            host=required("host", database),
            port=required("port", database),
            username=required("username", database),
            password=required("password", database),
            database=required("database", database),
        )
    else:
        # try ~/.mythtv/config.xml
        mythtv_config = Path("~/.mythtv/config.xml").expanduser()
        if Path(mythtv_config).is_file():
            logger.info(f"Loading DB config from file: {mythtv_config}")
            with open(mythtv_config, "r") as f:
                mythtv_cfg = f.read()
                root = ET.fromstring(mythtv_cfg)  # nosec B314 > python 3.6
                database = root.find("Database")
                if database:
                    db_config = DbConnectConfig(
                        host=database.findtext("Host") or "",
                        port=int(database.findtext("Port") or "0"),
                        username=database.findtext("UserName") or "",
                        password=database.findtext("Password") or "",
                        database=database.findtext("DatabaseName") or "",
                    )

    if db_config is None:
        raise ValueError("No MythTV database config found")
    else:
        logger.debug(f"Loaded DB config: {db_config}")

    myth_config: Optional[MythtvConfig] = None
    if "mythtv" in cfg:
        mythtv = cfg.get("mythtv")
        if mythtv and "api_base" in mythtv:
            myth_config = MythtvConfig(
                api_base=mythtv["api_base"],
                categories=mythtv["categories"] if "categories" in mythtv else {},
                storage_groups=mythtv["storage_groups"]
                if "storage_groups" in mythtv
                else {},
            )
    if myth_config is None:
        conn = mariadb.connect(
            host=db_config.host,
            port=db_config.port,
            database=db_config.database,
            user=db_config.username,
            password=db_config.password,
        )
        with conn.cursor(dictionary=True) as cursor:
            settings_select = """SELECT value, data, hostname FROM settings
WHERE value in ('BackendStatusPort', 'BackendServerAddr')"""
            cursor.execute(settings_select)
            settings = [to_setting(row) for row in cursor.fetchall()]

            def get_setting(name: str, host: Optional[str] = None) -> Optional[Setting]:
                return next(
                    (s for s in settings if s.name == name and s.host == host), None
                )

            # hostname match
            host = get_setting("BackendServerAddr", socket.gethostname())
            port = get_setting("BackendStatusPort", socket.gethostname())
            # localhost match
            if not host:
                host = get_setting("BackendServerAddr", "localhost")
            if not port:
                port = get_setting("BackendStatusPort", "localhost")
            # default match
            if not host:
                host = get_setting("BackendServerAddr")
            if not port:
                port = get_setting("BackendStatusPort")

            if host and port:
                myth_config = MythtvConfig(
                    api_base=f"http://{host.value}:{port.value}",
                    categories={},
                    storage_groups={},
                )
                logger.info(
                    f"Using MythTV API base: {myth_config.api_base} from DB settings"
                )

    if myth_config is None:
        raise ValueError("No MythTV API base URL found")

    oakesville_config = OakesvilleConfig(backup_dir=cfg["oakesville"]["backup_dir"])

    chat_config = ChatConfig(
        anthropic_version=cfg["chat"]["anthropic_version"],
        bedrock_models=cfg["chat"]["bedrock_models"],
        mythme_models=cfg["chat"]["mythme_models"],
        max_tokens=cfg["chat"]["max_tokens"],
        recommender=RecommenderConfig(
            system_prompt=cfg["chat"]["recommender"]["system_prompt"],
            context_enabled=cfg["chat"]["recommender"].get("context_enabled", False),
        ),
    )

    mythme_config = MythmeConfig(
        mythme_dir=f"{mythme_dir}",
        database=db_config,
        mythtv=myth_config,
        oakesville=oakesville_config,
        chat=chat_config,
    )

    if "dailyvid" in cfg:
        mythme_config.dailyvid = DailyVidConfig(psv_file=cfg["dailyvid"]["psv_file"])

    logger.debug(f"Loaded mythme config: {mythme_config}")

    return mythme_config


config: MythmeConfig = load_config()
