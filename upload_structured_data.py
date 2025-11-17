#!/usr/bin/env python3
"""
示例脚本：使用 SQLAlchemy 连接 MySQL 并插入结构化数据。

准备工作：
1. 安装依赖：pip install sqlalchemy mysql-connector-python python-dotenv
2. 在当前目录创建 .env 文件或以环境变量方式提供以下配置：
   MYSQL_HOST=localhost
   MYSQL_PORT=3306
   MYSQL_USER=root
   MYSQL_PASSWORD=secret
   MYSQL_DATABASE=demo_db
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from typing import Iterable, Sequence
from urllib.parse import quote_plus

from dotenv import load_dotenv
from sqlalchemy import Column, Date, Integer, Numeric, String, UniqueConstraint, create_engine
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.orm import DeclarativeBase, Session


@dataclass(frozen=True)
class WeatherRecord:
    city: str
    temperature_c: float
    humidity_pct: float
    recorded_at: date


class Base(DeclarativeBase):
    """SQLAlchemy Declarative Base。"""


class WeatherReading(Base):
    __tablename__ = "weather_readings"
    __table_args__ = (UniqueConstraint("city", "recorded_at", name="uq_city_date"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    city = Column(String(64), nullable=False)
    temperature_c = Column(Numeric(5, 2), nullable=False)
    humidity_pct = Column(Numeric(5, 2), nullable=False)
    recorded_at = Column(Date, nullable=False)


def load_config() -> dict:
    """读取环境变量配置。"""
    load_dotenv()
    try:
        return {
            "host": os.environ["MYSQL_HOST"],
            "port": int(os.environ.get("MYSQL_PORT", "3306")),
            "user": os.environ["MYSQL_USER"],
            "password": os.environ["MYSQL_PASSWORD"],
            "database": os.environ["MYSQL_DATABASE"],
        }
    except KeyError as exc:
        raise RuntimeError(f"缺少必要的环境变量：{exc}") from exc


def build_sqlalchemy_url(cfg: dict) -> str:
    """构建 SQLAlchemy MySQL 连接 URL。"""
    user = quote_plus(cfg["user"])
    password = cfg.get("password", "")
    if password:
        auth = f"{user}:{quote_plus(password)}"
    else:
        auth = user
    return (
        f"mysql+mysqlconnector://{auth}@{cfg['host']}:{cfg['port']}/"
        f"{cfg['database']}?charset=utf8mb4"
    )


def insert_weather_data(session: Session, rows: Sequence[WeatherRecord]) -> None:
    """批量插入或更新天气数据。"""
    if not rows:
        return

    stmt = mysql_insert(WeatherReading).values(
        [
            {
                "city": row.city,
                "temperature_c": row.temperature_c,
                "humidity_pct": row.humidity_pct,
                "recorded_at": row.recorded_at,
            }
            for row in rows
        ]
    )
    upsert_stmt = stmt.on_duplicate_key_update(
        temperature_c=stmt.inserted.temperature_c,
        humidity_pct=stmt.inserted.humidity_pct,
    )
    session.execute(upsert_stmt)


def sample_data() -> Iterable[WeatherRecord]:
    """构造示例结构化数据。"""
    return [
        WeatherRecord("Shanghai", 23.5, 72.0, date(2024, 6, 1)),
        WeatherRecord("Beijing", 20.1, 61.5, date(2024, 6, 1)),
        WeatherRecord("Shenzhen", 28.0, 78.3, date(2024, 6, 1)),
    ]


def main() -> None:
    cfg = load_config()
    engine = create_engine(
        build_sqlalchemy_url(cfg),
        echo=False,
        future=True,
        pool_pre_ping=True,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        insert_weather_data(session, list(sample_data()))
        session.commit()

    print("✅ 数据上传完成。")


if __name__ == "__main__":
    main()
