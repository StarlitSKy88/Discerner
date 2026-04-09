"""
统一日志配置模块
"""
import logging
import sys
from pathlib import Path
from typing import Optional


def setup_logger(
    name: str = "creator-to-agent",
    level: str = "INFO",
    log_file: Optional[Path] = None,
) -> logging.Logger:
    """
    配置并返回日志记录器。

    Args:
        name: 日志记录器名称
        level: 日志级别 (DEBUG, INFO, WARNING, ERROR)
        log_file: 日志文件路径（可选）

    Returns:
        配置好的 logging.Logger 实例
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # 避免重复添加 handler
    if logger.handlers:
        return logger

    # 格式
    fmt = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 控制台输出
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(fmt)
    logger.addHandler(console_handler)

    # 文件输出
    if log_file:
        log_file = Path(log_file)
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(fmt)
        logger.addHandler(file_handler)

    return logger


# 全局默认日志器
default_logger = setup_logger(
    name="creator-to-agent",
    level="INFO",
    log_file=Path(__file__).parent.parent / "logs" / "app.log",
)
