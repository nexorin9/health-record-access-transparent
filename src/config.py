"""配置模块 - 支持通过config.yaml或环境变量配置"""
import os
import yaml
from pathlib import Path
from typing import Optional


# 默认配置
DEFAULT_CONFIG = {
    # 深夜时间段（小时）
    "late_night_start": 23,  # 23:00
    "late_night_end": 6,     # 06:00

    # 高频访问阈值（单患者单日访问次数）
    "high_frequency_threshold": 10,

    # 敏感科室列表
    "sensitive_departments": [
        "精神科",
        "心理科",
        "传染病科",
        "性病科",
        "艾滋病科",
    ],

    # 跨法人检测（是否启用）
    "cross_region_check_enabled": True,

    # 数据路径
    "data_path": "src/data",

    # 导出设置
    "export": {
        "default_output_dir": "./exports",
        "html_template_path": "templates/access_dashboard.html",
    },

    # 日志级别
    "log_level": "INFO",
}


def load_config(config_path: Optional[str] = None) -> dict:
    """加载配置文件

    Args:
        config_path: 配置文件路径，如果为None则使用默认路径

    Returns:
        配置字典
    """
    # 如果没有指定路径，检查环境变量
    if config_path is None:
        config_path = os.environ.get("HAT_CONFIG_PATH")

    config = DEFAULT_CONFIG.copy()

    # 如果配置文件存在，加载并覆盖默认配置
    if config_path:
        config_file = Path(config_path)
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    user_config = yaml.safe_load(f)
                    if user_config:
                        # 深度合并配置
                        config = _deep_merge(config, user_config)
            except Exception as e:
                print(f"警告: 加载配置文件失败: {e}")

    return config


def _deep_merge(base: dict, override: dict) -> dict:
    """深度合并字典"""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def get_config() -> dict:
    """获取当前配置（支持缓存）"""
    global _config_cache
    if _config_cache is None:
        _config_cache = load_config()
    return _config_cache


def reload_config(config_path: Optional[str] = None) -> dict:
    """重新加载配置"""
    global _config_cache
    _config_cache = None
    return load_config(config_path)


# 全局配置缓存
_config_cache: Optional[dict] = None


# 示例配置文件内容
CONFIG_YAML_EXAMPLE = """# 健康档案读取透明化工具 - 配置文件
# 将此文件复制为 config.yaml 并修改相应配置

# 异常检测规则配置
anomaly_detection:
  # 深夜时间段（小时）：start=23, end=6 表示 23:00-06:00
  late_night:
    start: 23
    end: 6

  # 高频访问阈值（单患者单日访问次数）
  high_frequency_threshold: 10

  # 敏感科室列表（用于跨法人检测）
  sensitive_departments:
    - 精神科
    - 心理科
    - 传染病科
    - 性病科
    - 艾滋病科

  # 是否启用跨法人检测
  cross_region_check_enabled: true

# 数据路径配置
data:
  # 默认数据目录
  path: src/data

# 导出设置
export:
  # 默认导出目录
  default_output_dir: ./exports

  # HTML模板路径
  html_template_path: templates/access_dashboard.html

# 日志配置
logging:
  level: INFO
"""


def create_example_config(output_path: str = "config.yaml.example") -> None:
    """创建示例配置文件

    Args:
        output_path: 输出路径
    """
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(CONFIG_YAML_EXAMPLE)