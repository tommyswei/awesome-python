#!/usr/bin/env python3
"""
示例脚本：连接 MySQL 并插入结构化数据。

准备工作：
1. 安装依赖：pip install mysql-connector-python python-dotenv
2. 在当前目录创建 .env 文件或以环境变量方式提供以下配置：
   MYSQL_HOST=localhost
   MYSQL_PORT=3306
   MYSQL_USER=root
   MYSQL_PASSWORD=secret
   MYSQL_DATABASE=demo_db
"""

from __future__ import annotations

import os
from contextlib import closing
from dataclasses import dataclass
from typing import Iterable, Sequence

import mysql.connector
from dotenv import load_dotenv
from mysql.connector.connection import MySQLConnection
from mysql.connector.cursor import MySQLCursor


@dataclass(frozen=True)
class WeatherRecord:
    city: str
    temperature_c: float
    humidity_pct: float
    recorded_at: str  # yyyy-mm-dd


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


def connect_mysql(cfg: dict) -> MySQLConnection:
    """建立数据库连接。"""
    return mysql.connector.connect(**cfg)


def ensure_table(cursor: MySQLCursor) -> None:
    """创建示例表。"""
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS weather_readings (
            id INT AUTO_INCREMENT PRIMARY KEY,
            city VARCHAR(64) NOT NULL,
            temperature_c DECIMAL(5,2) NOT NULL,
            humidity_pct DECIMAL(5,2) NOT NULL,
            recorded_at DATE NOT NULL,
            UNIQUE KEY uq_city_date (city, recorded_at)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
    )


def insert_weather_data(cursor: MySQLCursor, rows: Sequence[WeatherRecord]) -> None:
    """批量插入数据。"""
    cursor.executemany(
        """
        INSERT INTO weather_readings (city, temperature_c, humidity_pct, recorded_at)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            temperature_c = VALUES(temperature_c),
            humidity_pct = VALUES(humidity_pct);
        """,
        [
            (row.city, row.temperature_c, row.humidity_pct, row.recorded_at)
            for row in rows
        ],
    )


def sample_data() -> Iterable[WeatherRecord]:
    """构造示例结构化数据。"""
    return [
        WeatherRecord("Shanghai", 23.5, 72.0, "2024-06-01"),
        WeatherRecord("Beijing", 20.1, 61.5, "2024-06-01"),
        WeatherRecord("Shenzhen", 28.0, 78.3, "2024-06-01"),
    ]


def main() -> None:
    cfg = load_config()
    with closing(connect_mysql(cfg)) as conn, closing(conn.cursor()) as cursor:
        ensure_table(cursor)
        insert_weather_data(cursor, list(sample_data()))
        conn.commit()
        print("✅ 数据上传完成。")


if __name__ == "__main__":
    main()
