"""时间线模块测试"""
import pytest
from datetime import datetime

from src.timeline import (
    TimelineBuilder,
    TimelineEvent,
    export_timeline_json,
    export_timeline_csv,
    sort_timeline_by_time,
    filter_timeline_by_date_range,
    get_anomaly_timeline_events
)
from src.models.access_log_models import AccessRecord


def create_test_record(
    record_id: str,
    patient_id: str,
    institution_id: str,
    timestamp: datetime,
    data_scope: str = '',
    access_type: str = '门诊读取'
) -> AccessRecord:
    """创建测试用访问记录"""
    return AccessRecord(
        record_id=record_id,
        patient_id=patient_id,
        card_number='CARD001',
        institution_id=institution_id,
        institution_name='测试医院',
        access_type=access_type,
        data_scope=data_scope,
        timestamp=timestamp,
        related_encounter_id=None,
        remarks=None
    )


class TestTimelineBuilder:
    """TimelineBuilder测试"""

    def test_build_patient_timeline(self):
        """测试构建患者时间线"""
        records = [
            create_test_record('R1', 'P001', 'I001', datetime(2024, 1, 1, 9, 0)),
            create_test_record('R2', 'P001', 'I002', datetime(2024, 1, 2, 14, 0)),
            create_test_record('R3', 'P001', 'I001', datetime(2024, 1, 3, 23, 30)),  # 深夜，异常
        ]

        builder = TimelineBuilder()
        timeline = builder.build_patient_timeline('P001', records)

        assert len(timeline) == 3
        assert timeline[0].timestamp == '2024-01-01 09:00:00'
        assert timeline[1].timestamp == '2024-01-02 14:00:00'
        assert timeline[2].timestamp == '2024-01-03 23:30:00'
        # 深夜记录应该是异常
        assert timeline[2].is_anomaly is True

    def test_build_patient_timeline_empty(self):
        """测试无记录时返回空列表"""
        builder = TimelineBuilder()
        timeline = builder.build_patient_timeline('P999', [])
        assert timeline == []

    def test_build_institution_timeline(self):
        """测试构建机构时间线"""
        records = [
            create_test_record('R1', 'P001', 'I001', datetime(2024, 1, 1, 9, 0)),
            create_test_record('R2', 'P002', 'I001', datetime(2024, 1, 1, 10, 0)),
            create_test_record('R3', 'P001', 'I002', datetime(2024, 1, 2, 9, 0)),
        ]

        builder = TimelineBuilder()
        timeline = builder.build_institution_timeline('I001', records)

        assert len(timeline) == 2
        assert all(e.institution_id == 'I001' for e in timeline)

    def test_build_multi_patient_timeline(self):
        """测试构建多患者时间线"""
        records = [
            create_test_record('R1', 'P001', 'I001', datetime(2024, 1, 1, 9, 0)),
            create_test_record('R2', 'P002', 'I001', datetime(2024, 1, 1, 10, 0)),
            create_test_record('R3', 'P003', 'I002', datetime(2024, 1, 1, 11, 0)),
        ]

        builder = TimelineBuilder()
        timeline = builder.build_multi_patient_timeline(records, ['P001', 'P002'])

        assert len(timeline) == 2

    def test_anomaly_detection_late_night(self):
        """测试深夜异常检测"""
        # 23:30 应该是异常
        record = create_test_record('R1', 'P001', 'I001', datetime(2024, 1, 1, 23, 30))
        builder = TimelineBuilder()
        timeline = builder.build_patient_timeline('P001', [record])
        assert timeline[0].is_anomaly is True

        # 09:00 不是异常
        record2 = create_test_record('R2', 'P001', 'I001', datetime(2024, 1, 1, 9, 0))
        timeline2 = builder.build_patient_timeline('P001', [record2])
        assert timeline2[0].is_anomaly is False

    def test_anomaly_detection_sensitive_department(self):
        """测试敏感科室异常检测"""
        record = create_test_record(
            'R1', 'P001', 'I001', datetime(2024, 1, 1, 9, 0),
            data_scope='精神科门诊'
        )
        builder = TimelineBuilder()
        timeline = builder.build_patient_timeline('P001', [record])
        assert timeline[0].is_anomaly is True


class TestTimelineEvent:
    """TimelineEvent数据类测试"""

    def test_to_dict(self):
        """测试转换为字典"""
        event = TimelineEvent(
            timestamp='2024-01-01 09:00:00',
            institution_name='测试医院',
            access_type='门诊读取',
            data_scope='全量数据',
            is_anomaly=False,
            record_id='R1',
            patient_id='P001',
            institution_id='I001',
            remarks='测试'
        )

        d = event.to_dict()
        assert d['timestamp'] == '2024-01-01 09:00:00'
        assert d['institution_name'] == '测试医院'
        assert d['is_anomaly'] is False


class TestExportFunctions:
    """导出功能测试"""

    def test_export_timeline_json(self, tmp_path):
        """测试JSON导出"""
        timeline = [
            TimelineEvent(
                timestamp='2024-01-01 09:00:00',
                institution_name='测试医院',
                access_type='门诊读取',
                data_scope='全量',
                is_anomaly=False,
                record_id='R1',
                patient_id='P001',
                institution_id='I001'
            )
        ]

        output_path = tmp_path / 'timeline.json'
        export_timeline_json(timeline, str(output_path))

        assert output_path.exists()

    def test_export_timeline_csv(self, tmp_path):
        """测试CSV导出"""
        timeline = [
            TimelineEvent(
                timestamp='2024-01-01 09:00:00',
                institution_name='测试医院',
                access_type='门诊读取',
                data_scope='全量',
                is_anomaly=False,
                record_id='R1',
                patient_id='P001',
                institution_id='I001'
            )
        ]

        output_path = tmp_path / 'timeline.csv'
        export_timeline_csv(timeline, str(output_path))

        assert output_path.exists()

    def test_export_empty_timeline_csv(self, tmp_path):
        """测试空时间线CSV导出（不抛错）"""
        output_path = tmp_path / 'empty.csv'
        export_timeline_csv([], str(output_path))
        # 空文件不应该创建
        assert not output_path.exists() or output_path.stat().st_size == 0


class TestTimelineUtilityFunctions:
    """工具函数测试"""

    def test_sort_timeline_by_time_ascending(self):
        """测试按时间升序排列"""
        timeline = [
            TimelineEvent('2024-01-03 09:00:00', '医院A', '读取', '', False, 'R3', 'P001', 'I001'),
            TimelineEvent('2024-01-01 09:00:00', '医院A', '读取', '', False, 'R1', 'P001', 'I001'),
            TimelineEvent('2024-01-02 09:00:00', '医院A', '读取', '', False, 'R2', 'P001', 'I001'),
        ]

        sorted_tl = sort_timeline_by_time(timeline)
        assert sorted_tl[0].timestamp == '2024-01-01 09:00:00'
        assert sorted_tl[2].timestamp == '2024-01-03 09:00:00'

    def test_sort_timeline_by_time_descending(self):
        """测试按时间降序排列"""
        timeline = [
            TimelineEvent('2024-01-01 09:00:00', '医院A', '读取', '', False, 'R1', 'P001', 'I001'),
            TimelineEvent('2024-01-02 09:00:00', '医院A', '读取', '', False, 'R2', 'P001', 'I001'),
            TimelineEvent('2024-01-03 09:00:00', '医院A', '读取', '', False, 'R3', 'P001', 'I001'),
        ]

        sorted_tl = sort_timeline_by_time(timeline, descending=True)
        assert sorted_tl[0].timestamp == '2024-01-03 09:00:00'

    def test_filter_timeline_by_date_range(self):
        """测试按日期范围筛选"""
        timeline = [
            TimelineEvent('2024-01-01 09:00:00', '医院A', '读取', '', False, 'R1', 'P001', 'I001'),
            TimelineEvent('2024-01-15 09:00:00', '医院A', '读取', '', False, 'R2', 'P001', 'I001'),
            TimelineEvent('2024-02-01 09:00:00', '医院A', '读取', '', False, 'R3', 'P001', 'I001'),
        ]

        filtered = filter_timeline_by_date_range(timeline, '2024-01-01', '2024-01-31')
        assert len(filtered) == 2

    def test_get_anomaly_timeline_events(self):
        """测试获取异常事件"""
        timeline = [
            TimelineEvent('2024-01-01 09:00:00', '医院A', '读取', '', False, 'R1', 'P001', 'I001'),
            TimelineEvent('2024-01-01 23:00:00', '医院A', '读取', '', True, 'R2', 'P001', 'I001'),
            TimelineEvent('2024-01-02 09:00:00', '医院A', '读取', '', True, 'R3', 'P001', 'I001'),
        ]

        anomalies = get_anomaly_timeline_events(timeline)
        assert len(anomalies) == 2
        assert all(e.is_anomaly for e in anomalies)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])