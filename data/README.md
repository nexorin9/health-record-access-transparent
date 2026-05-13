# 示例数据

本目录存放模拟数据文件，用于演示和测试。

## 数据文件

- `access_records.csv`: 健康卡访问记录
- `institutions.csv`: 医疗机构信息

## 生成数据

运行以下命令生成模拟数据：

```bash
cd src
python -c "from data.sample_data_generator import SampleDataGenerator; g = SampleDataGenerator(); g.generate_all()"
```