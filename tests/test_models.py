"""数据模型测试"""
import pytest
from datetime import datetime
from src.models.access_log_models import (
    AccessRecord,
    Institution,
    PatientProfile,
    HealthCardAccessLog
)


class TestAccessRecord:
    """测试访问记录数据类"""

    def test_create_access_record(self):
        record = AccessRecord(
            record_id="R001",
            patient_id="P001",
            card_number="HC123456",
            institution_id="I001",
            institution_name="测试医院",
            access_type="读取",
            data_scope="病历首页",
            timestamp=datetime(2024, 1, 8, 9, 7, 44)
        )
        assert record.record_id == "R001"
        assert record.patient_id == "P001"
        assert record.institution_name == "测试医院"
        assert record.access_type == "读取"

    def test_access_record_str(self):
        record = AccessRecord(
            record_id="R001",
            patient_id="P001",
            card_number="HC123456",
            institution_id="I001",
            institution_name="测试医院",
            access_type="读取",
            data_scope="病历首页",
            timestamp=datetime(2024, 1, 8, 9, 7, 44)
        )
        str_repr = str(record)
        assert "测试医院" in str_repr
        assert "读取" in str_repr


class TestInstitution:
    """测试机构数据类"""

    def test_create_institution(self):
        inst = Institution(
            institution_id="I001",
            name="测试医院",
            type="三甲医院",
            region="北京",
            is_medical_alliance_member=True
        )
        assert inst.institution_id == "I001"
        assert inst.name == "测试医院"
        assert inst.is_medical_alliance_member is True


class TestPatientProfile:
    """测试患者数据类"""

    def test_create_patient_profile(self):
        patient = PatientProfile(
            patient_id="P001",
            name="张三",
            region="北京",
            card_number="HC123456",
            enrollment_date=datetime(2024, 1, 1)
        )
        assert patient.patient_id == "P001"
        assert patient.name == "张三"


class TestHealthCardAccessLog:
    """测试健康卡访问日志聚合类"""

    def test_create_empty_log(self):
        log = HealthCardAccessLog(patient_id="P001")
        assert log.patient_id == "P001"
        assert log.get_record_count() == 0
        assert log.get_institution_count() == 0

    def test_add_record(self):
        log = HealthCardAccessLog(patient_id="P001")
        record = AccessRecord(
            record_id="R001",
            patient_id="P001",
            card_number="HC123456",
            institution_id="I001",
            institution_name="测试医院",
            access_type="读取",
            data_scope="病历首页",
            timestamp=datetime(2024, 1, 8, 9, 7, 44)
        )
        log.add_record(record)
        assert log.get_record_count() == 1
        assert log.get_institution_count() == 1

    def test_add_multiple_records_same_institution(self):
        log = HealthCardAccessLog(patient_id="P001")
        record1 = AccessRecord(
            record_id="R001",
            patient_id="P001",
            card_number="HC123456",
            institution_id="I001",
            institution_name="测试医院",
            access_type="读取",
            data_scope="病历首页",
            timestamp=datetime(2024, 1, 8, 9, 7, 44)
        )
        record2 = AccessRecord(
            record_id="R002",
            patient_id="P001",
            card_number="HC123456",
            institution_id="I001",
            institution_name="测试医院",
            access_type="查询",
            data_scope="检验报告",
            timestamp=datetime(2024, 1, 9, 10, 0, 0)
        )
        log.add_record(record1)
        log.add_record(record2)
        assert log.get_record_count() == 2
        assert log.get_institution_count() == 1  # 同一机构

    def test_data_scope_distribution(self):
        log = HealthCardAccessLog(patient_id="P001")
        record1 = AccessRecord(
            record_id="R001", patient_id="P001", card_number="HC123456",
            institution_id="I001", institution_name="测试医院",
            access_type="读取", data_scope="病历首页",
            timestamp=datetime(2024, 1, 8, 9, 7, 44)
        )
        record2 = AccessRecord(
            record_id="R002", patient_id="P001", card_number="HC123456",
            institution_id="I001", institution_name="测试医院",
            access_type="读取", data_scope="检验报告",
            timestamp=datetime(2024, 1, 9, 10, 0, 0)
        )
        record3 = AccessRecord(
            record_id="R003", patient_id="P001", card_number="HC123456",
            institution_id="I001", institution_name="测试医院",
            access_type="读取", data_scope="病历首页",
            timestamp=datetime(2024, 1, 10, 11, 0, 0)
        )
        log.add_record(record1)
        log.add_record(record2)
        log.add_record(record3)

        distribution = log.get_data_scope_distribution()
        assert distribution["病历首页"] == 2
        assert distribution["检验报告"] == 1

    def test_first_and_last_access_time(self):
        log = HealthCardAccessLog(patient_id="P001")
        record1 = AccessRecord(
            record_id="R001", patient_id="P001", card_number="HC123456",
            institution_id="I001", institution_name="测试医院",
            access_type="读取", data_scope="病历首页",
            timestamp=datetime(2024, 1, 8, 9, 7, 44)
        )
        record2 = AccessRecord(
            record_id="R002", patient_id="P001", card_number="HC123456",
            institution_id="I001", institution_name="测试医院",
            access_type="读取", data_scope="检验报告",
            timestamp=datetime(2024, 1, 15, 10, 0, 0)
        )
        log.add_record(record1)
        log.add_record(record2)

        first = log.get_first_access_time()
        last = log.get_last_access_time()
        assert first == datetime(2024, 1, 8, 9, 7, 44)
        assert last == datetime(2024, 1, 15, 10, 0, 0)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])