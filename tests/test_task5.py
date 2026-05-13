"""Task 5 测试：日志聚合引擎 - 按患者聚合"""
import sys
sys.path.insert(0, ".")

from datetime import datetime
from src.models.access_log_models import AccessRecord, HealthCardAccessLog
from src.aggregator.patient_aggregator import (
    PatientAggregator,
    get_patient_summary,
    sort_patients_by_access_count,
    get_top_accessed_patients
)
from src.loaders.csv_loader import CSVLoader


def test_aggregate_by_patient():
    """测试按患者聚合功能"""
    # 创建测试数据
    records = [
        AccessRecord(
            record_id="R001",
            patient_id="P001",
            card_number="CARD001",
            institution_id="I001",
            institution_name="测试医院",
            access_type="读取",
            data_scope="病历首页",
            timestamp=datetime(2024, 1, 1, 10, 0),
        ),
        AccessRecord(
            record_id="R002",
            patient_id="P001",
            card_number="CARD001",
            institution_id="I002",
            institution_name="社区医院",
            access_type="读取",
            data_scope="检验报告",
            timestamp=datetime(2024, 1, 2, 14, 30),
        ),
        AccessRecord(
            record_id="R003",
            patient_id="P002",
            card_number="CARD002",
            institution_id="I001",
            institution_name="测试医院",
            access_type="查询",
            data_scope="处方",
            timestamp=datetime(2024, 1, 1, 11, 0),
        ),
    ]

    # 测试聚合
    patient_logs = PatientAggregator.aggregate_by_patient(records)

    assert len(patient_logs) == 2, f"Expected 2 patients, got {len(patient_logs)}"
    assert "P001" in patient_logs, "P001 should be in patient_logs"
    assert "P002" in patient_logs, "P002 should be in patient_logs"

    assert patient_logs["P001"].get_record_count() == 2, "P001 should have 2 records"
    assert patient_logs["P002"].get_record_count() == 1, "P002 should have 1 record"

    print("✓ test_aggregate_by_patient passed")


def test_patient_summary():
    """测试患者摘要功能"""
    log = HealthCardAccessLog(
        patient_id="P001",
        records=[
            AccessRecord(
                record_id="R001",
                patient_id="P001",
                card_number="CARD001",
                institution_id="I001",
                institution_name="测试医院",
                access_type="读取",
                data_scope="病历首页",
                timestamp=datetime(2024, 1, 1, 10, 0),
            ),
            AccessRecord(
                record_id="R002",
                patient_id="P001",
                card_number="CARD001",
                institution_id="I002",
                institution_name="社区医院",
                access_type="修改",
                data_scope="检验报告",
                timestamp=datetime(2024, 1, 2, 14, 30),
            ),
        ],
        total_count=2,
        institutions=["I001", "I002"]
    )

    summary = get_patient_summary(log)

    assert summary["patient_id"] == "P001"
    assert summary["total_access_count"] == 2
    assert summary["institution_count"] == 2
    assert "读取" in summary["access_types"]
    assert "修改" in summary["access_types"]
    assert summary["data_scope_distribution"]["病历首页"] == 1
    assert summary["data_scope_distribution"]["检验报告"] == 1

    print("✓ test_patient_summary passed")


def test_sort_and_top_patients():
    """测试排序和Top N功能"""
    # 注意：HealthCardAccessLog 的 get_record_count() 返回 len(records)
    # 需要通过 add_record 来正确设置记录
    p3_log = HealthCardAccessLog(patient_id="P003", records=[], total_count=0, institutions=[])
    p1_log = HealthCardAccessLog(patient_id="P001", records=[], total_count=0, institutions=[])
    p2_log = HealthCardAccessLog(patient_id="P002", records=[], total_count=0, institutions=[])

    # 添加假记录以模拟不同的访问次数
    for i in range(5):
        p3_log.add_record(AccessRecord(
            record_id=f"R3_{i}", patient_id="P003", card_number="C3",
            institution_id="I1", institution_name="医院", access_type="读取",
            data_scope="病历", timestamp=datetime(2024, 1, 1)
        ))
    for i in range(2):
        p1_log.add_record(AccessRecord(
            record_id=f"R1_{i}", patient_id="P001", card_number="C1",
            institution_id="I1", institution_name="医院", access_type="读取",
            data_scope="病历", timestamp=datetime(2024, 1, 1)
        ))
    for i in range(8):
        p2_log.add_record(AccessRecord(
            record_id=f"R2_{i}", patient_id="P002", card_number="C2",
            institution_id="I1", institution_name="医院", access_type="读取",
            data_scope="病历", timestamp=datetime(2024, 1, 1)
        ))

    patient_logs = {
        "P003": p3_log,
        "P001": p1_log,
        "P002": p2_log,
    }

    # 测试排序
    sorted_list = sort_patients_by_access_count(patient_logs)
    assert sorted_list[0][0] == "P002", f"P002 should be first (8 records), got {sorted_list[0][0]}"
    assert sorted_list[1][0] == "P003", f"P003 should be second (5 records), got {sorted_list[1][0]}"
    assert sorted_list[2][0] == "P001", f"P001 should be third (2 records), got {sorted_list[2][0]}"

    # 测试Top N
    top_2 = get_top_accessed_patients(patient_logs, n=2)
    assert len(top_2) == 2
    assert top_2[0][0] == "P002"

    print("✓ test_sort_and_top_patients passed")


def test_with_real_data():
    """使用真实数据测试聚合引擎"""
    loader = CSVLoader()
    records = loader.load_access_records("src/data/access_records.csv")

    if not records:
        print("⚠ No records loaded, skipping real data test")
        return

    patient_logs = PatientAggregator.aggregate_by_patient(records)
    summary = get_patient_summary(patient_logs["P001"]) if "P001" in patient_logs else None

    print(f"✓ Loaded {len(records)} records, aggregated into {len(patient_logs)} patients")
    if summary:
        print(f"  Sample patient P001: {summary['total_access_count']} accesses, {summary['institution_count']} institutions")

    print("✓ test_with_real_data passed")


if __name__ == "__main__":
    test_aggregate_by_patient()
    test_patient_summary()
    test_sort_and_top_patients()
    test_with_real_data()
    print("\n✅ All Task 5 tests passed!")