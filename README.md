# 健康档案读取透明化工具

为患者提供可读的电子健康档案被查日志：哪些机构、何时、因为什么读取了自己的电子健康卡数据。

## 功能特性

- **患者视角日志查询**：按患者ID查询其健康档案被读取的全部记录
- **机构统计**：统计各医疗机构的健康档案访问情况
- **异常检测**：自动识别异常访问模式（深夜读取、高频访问等）
- **可视化报告**：支持CLI表格展示和HTML可视化报告
- **数据导出**：支持CSV/JSON格式导出，便于进一步分析
- **规则可配置化**：通过YAML文件定义和调整检测规则

## 技术架构

- Python 3.10+
- 纯Python实现，无外部数据库依赖
- CLI工具（使用rich库美化输出）
- 单文件HTML可视化（无需Web服务器）

## 安装

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本命令

```bash
# 查看帮助
python -m src --help

# 查询患者访问记录
python -m src --patient-id P001

# 查看整体摘要
python -m src --summary

# 查看异常报告
python -m src --anomaly

# 查询机构统计
python -m src --institution-id I001
```

### 输出格式

```bash
# 表格输出（默认）
python -m src --summary

# JSON输出
python -m src --summary --output-format json

# 指定输出格式
python -m src --patient-id P001 --output-format table
```

### 数据导出

```bash
# 导出完整报告到目录（CSV/JSON格式）
python -m src --export ./exports

# 导出指定患者日志
python -m src --export ./exports --patient-id P001

# 导出HTML报告
python -m src --export-html health_report.html
```

### 自定义数据路径

```bash
# 指定数据目录
python -m src --load-data /path/to/data --summary
```

### 运行演示脚本

```bash
# Windows
scripts\run_demo.bat

# 或直接运行
python scripts/demo_runner.py
```

## 命令行参数

| 参数 | 说明 |
|------|------|
| `--help` | 显示帮助信息 |
| `--load-data PATH` | 指定数据目录（默认：src/data） |
| `--patient-id ID` | 查询指定患者ID的访问记录 |
| `--institution-id ID` | 查询指定机构的访问统计 |
| `--anomaly` | 执行异常检测并显示报告 |
| `--summary` | 显示整体统计摘要 |
| `--output-format FORMAT` | 输出格式：table（默认）/ json / html |
| `--top-n N` | 排名显示前N条（默认：10） |
| `--export DIR` | 导出报告到指定目录（CSV/JSON格式） |
| `--export-html FILE` | 导出HTML报告到指定文件 |

## 数据格式

### 访问记录 CSV（access_records.csv）

| 字段 | 说明 | 示例 |
|------|------|------|
| record_id | 记录ID | R001 |
| patient_id | 患者ID | P001 |
| card_number | 健康卡号 | HC123456789 |
| institution_id | 机构ID | I001 |
| institution_name | 机构名称 | 复旦大学附属中山医院 |
| access_type | 访问类型 | 读取/修改/查询 |
| data_scope | 数据范围 | 病历首页/检验报告/影像报告/处方等 |
| timestamp | 访问时间 | 2024-01-08 09:07:44 |
| related_encounter_id | 就诊ID | ENC001 |
| remarks | 备注 | - |

### 机构信息 CSV（institutions.csv）

| 字段 | 说明 | 示例 |
|------|------|------|
| institution_id | 机构ID | I001 |
| name | 机构名称 | 复旦大学附属中山医院 |
| type | 机构类型 | 三甲医院/基层医疗机构/专科医院 |
| region | 所属区域 | 上海 |
| is_medical_alliance_member | 是否医联体成员 | true/false |

## 异常检测规则

### 内置规则

1. **深夜访问检测（LateNightAccessRule）**
   - 检测时间：23:00 - 06:00
   - 严重程度：warn

2. **高频访问检测（HighFrequencyAccessRule）**
   - 单患者单日访问次数阈值：默认10次
   - 严重程度：warn

3. **敏感科室跨法人检测（SensitiveDepartmentCrossRegionRule）**
   - 检测敏感科室：精神科、心理科、传染病科、性病科、艾滋病科
   - 严重程度：warn

### 可配置化规则

规则通过YAML文件定义，位于 `rules/` 目录：

```yaml
# rules/late_night.yaml
rule_type: late_night
name: 深夜访问检测
enabled: true
parameters:
  start_hour: 23
  end_hour: 6
severity: warn
```

可通过 `DynamicRuleEngine` 从YAML文件加载规则。

## 配置

### 环境变量

- `HAT_CONFIG_PATH`：配置文件路径

### 配置文件（config.yaml）

```yaml
# 异常检测规则配置
anomaly_detection:
  # 深夜时间段
  late_night:
    start: 23
    end: 6

  # 高频访问阈值
  high_frequency_threshold: 10

  # 敏感科室列表
  sensitive_departments:
    - 精神科
    - 心理科
    - 传染病科

  # 是否启用跨法人检测
  cross_region_check_enabled: true

# 数据路径配置
data:
  path: src/data

# 导出设置
export:
  default_output_dir: ./exports
  html_template_path: templates/access_dashboard.html

# 日志配置
logging:
  level: INFO
```

## 项目结构

```
health-record-access-transparent/
├── src/
│   ├── __init__.py
│   ├── __main__.py           # CLI入口
│   ├── config.py             # 配置模块
│   ├── rule_loader.py        # 规则加载器
│   ├── models/               # 数据模型
│   │   ├── __init__.py
│   │   └── access_log_models.py
│   ├── loaders/              # 数据加载
│   │   ├── __init__.py
│   │   └── csv_loader.py
│   ├── aggregator/           # 数据聚合
│   │   ├── __init__.py
│   │   ├── patient_aggregator.py
│   │   └── institution_aggregator.py
│   ├── anomaly/             # 异常检测
│   │   ├── __init__.py
│   │   ├── rule_engine.py
│   │   └── rules.py
│   ├── timeline/             # 时间线
│   │   └── __init__.py
│   ├── cli/                 # CLI模块
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── rich_display.py
│   │   ├── export.py
│   │   └── html_exporter.py
│   └── data/                # 示例数据
│       ├── __init__.py
│       └── sample_data_generator.py
├── scripts/
│   ├── demo_runner.py        # 演示脚本
│   └── run_demo.bat          # Windows批处理
├── rules/                   # 可配置规则
│   ├── late_night.yaml
│   ├── sensitive_department.yaml
│   └── high_frequency.yaml
├── templates/
│   └── access_dashboard.html # HTML可视化模板
├── requirements.txt          # 依赖
├── config.yaml.example       # 配置示例
└── README.md
```

## 常见问题

### Q: 如何生成新的模拟数据？
```bash
cd src
python -c "from data.sample_data_generator import SampleDataGenerator; g = SampleDataGenerator(); g.generate_all()"
```

### Q: 如何添加新的异常检测规则？
在 `rules/` 目录创建新的YAML文件，定义规则类型和参数。

### Q: HTML报告可以离线使用吗？
可以，HTML报告内嵌所有CSS和JS，无外部依赖，可直接在浏览器中打开。

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |