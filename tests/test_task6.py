"""Task 6 测试 - 机构维度聚合引擎"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import datetime
from src.aggregator.institution_aggregator import (
    InstitutionAggregator,
    AccessStats,
    get_institution_summary,
    sort_institutions_by_count,
    detect_high_frequency_institutions
)
from src.models.access_log_models import AccessRecord


def create_test_records():
    """创建测试数据"""
    records = [
        AccessRecord(
            record_id="R001",
            patient_id="P001",
            card_number="CARD001",
            institution_id="I001",
            institution_name="测试医院A",
            access_type="读取",
            data_scope="病历首页",
            timestamp=datetime(2024, 1, 15, 9, 0)
        ),
        AccessRecord(
            record_id="R002",
            patient_id="P001",
            card_number="CARD001",
            institution_id="I001",
            institution_name="测试医院A",
            access_type="读取",
            data_scope="检验报告",
            timestamp=datetime(2024, 1, 16, 10, 0)
        ),
        AccessRecord(
            record_id="R003",
            patient_id="P002",
            card_number="CARD002",
            institution_id="I001",
            institution_name="测试医院A",
            access_type="查询",
            data_scope="处方",
            timestamp=datetime(2024, 1, 17, 14, 0)
        ),
        AccessRecord(
            record_id="R004",
            patient_id="P003",
            card_number="CARD003",
            institution_id="I002",
            institution_name="测试医院B",
            access_type="读取",
            data_scope="影像报告",
            timestamp=datetime(2024, 2, 1, 8, 30)
        ),
    ]
    return records


def test_aggregate_by_institution():
    """测试按机构聚合"""
    records = create_test_records()
    stats_dict = InstitutionAggregator.aggregate_by_institution(records)

    assert "I001" in stats_dict, "I001 should be in stats"
    assert "I002" in stats_dict, "I002 should be in stats"

    # I001 应该有3条记录
    assert stats_dict["I001"].access_count == 3, f"I001 should have 3 accesses, got {stats_dict['I001'].access_count}"
    assert stats_dict["I001"].institution_name == "测试医院A"

    # I002 应该有1条记录
    assert stats_dict["I002"].access_count == 1, f"I002 should have 1 access, got {stats_dict['I002'].access_count}"

    print("✓ test_aggregate_by_institution passed")


def test_calculate_patient_counts():
    """测试患者数计算"""
    records = create_test_records()
    stats_dict = InstitutionAggregator.aggregate_by_institution(records)
    stats_dict = InstitutionAggregator.calculate_patient_counts(stats_dict, records)

    # I001 有2个患者(P001, P002)
    assert stats_dict["I001"].patient_count == 2, f"I001 should have 2 patients, got {stats_dict['I001'].patient_count}"

    # I002 有1个患者(P003)
    assert stats_dict["I002"].patient_count == 1, f"I002 should have 1 patient, got {stats_dict['I002'].patient_count}"

    print("✓ test_calculate_patient_counts passed")


def test_sort_institutions_by_count():
    """测试机构排序"""
    records = create_test_records()
    stats_dict = InstitutionAggregator.aggregate_by_institution(records)
    stats_dict = InstitutionAggregator.calculate_patient_counts(stats_dict, records)

    sorted_list = InstitutionAggregator.sort_institutions_by_count(stats_dict)

    # I001 应该有3条记录，I002有1条，所以I001应该排前面
    assert sorted_list[0][0] == "I001", "I001 should be first (3 accesses)"
    assert sorted_list[1][0] == "I002", "I002 should be second (1 access)"

    print("✓ test_sort_institutions_by_count passed")


def test_detect_high_frequency():
    """测试高频机构检测"""
    records = create_test_records()
    stats_dict = InstitutionAggregator.aggregate_by_institution(records)
    stats_dict = InstitutionAggregator.calculate_patient_counts(stats_dict, records)

    # 阈值设为2，I001(3次)应该被检测到
    high_freq = InstitutionAggregator.detect_high_frequency_institutions(stats_dict, threshold=2)

    assert len(high_freq) == 1, f"Should detect 1 high frequency institution, got {len(high_freq)}"
    assert high_freq[0][0] == "I001", "I001 should be high frequency"

    # 阈值设为10，应该没有机构被检测到
    high_freq = InstitutionAggregator.detect_high_frequency_institutions(stats_dict, threshold=10)
    assert len(high_freq) == 0, f"No institutions should exceed threshold 10"

    print("✓ test_detect_high_frequency passed")


def test_get_institution_summary():
    """测试机构摘要生成"""
    records = create_test_records()
    stats_dict = InstitutionAggregator.aggregate_by_institution(records)
    stats_dict = InstitutionAggregator.calculate_patient_counts(stats_dict, records)

    summary = get_institution_summary(stats_dict["I001"])

    assert "测试医院A" in summary
    assert "访问次数: 3" in summary
    assert "患者人数: 2" in summary

    print("✓ test_get_institution_summary passed")


def test_with_real_data():
    """使用真实数据文件测试"""
    data_path = os.path.join(os.path.dirname(__file__), "..", "src", "data", "access_records.csv")

    if not os.path.exists(data_path):
        print(f"⚠ {data_path} not found, skipping real data test")
        return

    from src.loaders.csv_loader import CSVLoader

    records = CSVLoader.load_access_records(data_path)
    assert len(records) > 0, "Should load records from CSV"

    stats_dict = InstitutionAggregator.aggregate_by_institution(records)
    stats_dict = InstitutionAggregator.calculate_patient_counts(stats_dict, records)

    sorted_list = InstitutionAggregator.sort_institutions_by_count(stats_dict)

    print(f"  Loaded {len(records)} records, {len(stats_dict)} institutions")
    print(f"  Top institution: {sorted_list[0][0]} with {sorted_list[0][1].access_count} accesses")

    print("✓ test_with_real_data passed")


if __name__ == "__main__":
    test_aggregate_by_institution()
    test_calculate_patient_counts()
    test_sort_institutions_by_count()
    test_detect_high_frequency()
    test_get_institution_summary()
    test_with_real_data()

    print("\n✅ All Task 6 tests passed!")