"""数据加载器测试"""
import pytest
import csv
import tempfile
from pathlib import Path
from datetime import datetime
from src.loaders.csv_loader import CSVLoader, DataLoaderFacade
from src.models.access_log_models import AccessRecord


class TestCSVLoader:
    """测试CSV加载器"""

    def setup_method(self):
        """创建临时测试数据"""
        self.temp_dir = tempfile.mkdtemp()
        self.access_records_file = Path(self.temp_dir) / "access_records.csv"
        self.institutions_file = Path(self.temp_dir) / "institutions.csv"

        # 创建测试访问记录
        with open(self.access_records_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'record_id', 'patient_id', 'card_number', 'institution_id',
                'institution_name', 'access_type', 'data_scope', 'timestamp',
                'related_encounter_id', 'remarks'
            ])
            writer.writerow([
                'R001', 'P001', 'HC123456', 'I001', '测试医院',
                '读取', '病历首页', '2024-01-08 09:07:44', 'ENC001', ''
            ])
            writer.writerow([
                'R002', 'P001', 'HC123456', 'I002', '测试诊所',
                '查询', '检验报告', '2024-01-15 10:00:00', 'ENC002', ''
            ])

        # 创建测试机构
        with open(self.institutions_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['institution_id', 'name', 'type', 'region', 'is_medical_alliance_member'])
            writer.writerow(['I001', '测试医院', '三甲医院', '北京', 'true'])
            writer.writerow(['I002', '测试诊所', '基层医疗机构', '上海', 'false'])

    def test_load_access_records(self):
        loader = CSVLoader()
        records = loader.load_access_records(str(self.access_records_file))

        assert len(records) == 2
        assert records[0].patient_id == "P001"
        assert records[0].institution_name == "测试医院"
        assert records[1].access_type == "查询"

    def test_load_institutions(self):
        loader = CSVLoader()
        institutions = loader.load_institutions(str(self.institutions_file))

        assert len(institutions) == 2
        assert institutions[0].name == "测试医院"
        assert institutions[0].is_medical_alliance_member is True

    def test_data_validation(self):
        loader = CSVLoader()
        # 测试空文件
        empty_file = Path(self.temp_dir) / "empty.csv"
        empty_file.write_text("record_id,patient_id\n", encoding='utf-8')

        records = loader.load_access_records(str(empty_file))
        # 跳过表头后无数据
        assert len(records) == 0


class TestDataLoaderFacade:
    """测试数据加载门面"""

    def setup_method(self):
        """创建临时测试数据"""
        self.temp_dir = tempfile.mkdtemp()
        self.access_records_file = Path(self.temp_dir) / "access_records.csv"

        with open(self.access_records_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'record_id', 'patient_id', 'card_number', 'institution_id',
                'institution_name', 'access_type', 'data_scope', 'timestamp',
                'related_encounter_id', 'remarks'
            ])
            writer.writerow([
                'R001', 'P001', 'HC123456', 'I001', '测试医院',
                '读取', '病历首页', '2024-01-08 09:07:44', 'ENC001', ''
            ])

    def test_load_access_records(self):
        facade = DataLoaderFacade()
        records = facade.load_access_records(str(self.access_records_file))

        assert len(records) == 1
        assert records[0].record_id == "R001"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])