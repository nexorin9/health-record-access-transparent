"""时间线重建模块 - 将访问记录按时序重建"""
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional
import json
import csv
from pathlib import Path

from ..models.access_log_models import AccessRecord


@dataclass
class TimelineEvent:
    """时间线事件"""
    timestamp: str
    institution_name: str
    access_type: str
    data_scope: str
    is_anomaly: bool
    record_id: str
    patient_id: str
    institution_id: str
    remarks: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


class TimelineBuilder:
    """时间线构建器"""

    def __init__(self, anomaly_rules: Optional[list] = None):
        """
        初始化时间线构建器

        Args:
            anomaly_rules: 异常规则列表，每个规则是 (rule_name, check_function)
        """
        self.anomaly_rules = anomaly_rules or []

    def _is_anomaly(self, record: AccessRecord) -> bool:
        """检查记录是否异常"""
        # 简单规则：深夜读取 (23:00-06:00)
        hour = record.timestamp.hour
        if hour >= 23 or hour < 6:
            return True

        # 检查是否涉及敏感科室
        if record.data_scope and '精神科' in record.data_scope:
            return True

        return False

    def build_patient_timeline(
        self,
        patient_id: str,
        records: list[AccessRecord]
    ) -> list[TimelineEvent]:
        """
        构建患者的时间线

        Args:
            patient_id: 患者ID
            records: 该患者的所有访问记录

        Returns:
            TimelineEvent列表，按时间排序
        """
        # 筛选该患者的记录
        patient_records = [r for r in records if r.patient_id == patient_id]

        # 按时间排序
        sorted_records = sorted(patient_records, key=lambda r: r.timestamp)

        # 转换为时间线事件
        timeline = []
        for record in sorted_records:
            event = TimelineEvent(
                timestamp=record.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                institution_name=record.institution_name,
                access_type=record.access_type,
                data_scope=record.data_scope or '',
                is_anomaly=self._is_anomaly(record),
                record_id=record.record_id,
                patient_id=record.patient_id,
                institution_id=record.institution_id,
                remarks=record.remarks
            )
            timeline.append(event)

        return timeline

    def build_institution_timeline(
        self,
        institution_id: str,
        records: list[AccessRecord]
    ) -> list[TimelineEvent]:
        """
        构建机构的时间线

        Args:
            institution_id: 机构ID
            records: 该机构的所有访问记录

        Returns:
            TimelineEvent列表，按时间排序
        """
        # 筛选该机构的记录
        institution_records = [r for r in records if r.institution_id == institution_id]

        # 按时间排序
        sorted_records = sorted(institution_records, key=lambda r: r.timestamp)

        # 转换为时间线事件
        timeline = []
        for record in sorted_records:
            event = TimelineEvent(
                timestamp=record.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                institution_name=record.institution_name,
                access_type=record.access_type,
                data_scope=record.data_scope or '',
                is_anomaly=self._is_anomaly(record),
                record_id=record.record_id,
                patient_id=record.patient_id,
                institution_id=record.institution_id,
                remarks=record.remarks
            )
            timeline.append(event)

        return timeline

    def build_multi_patient_timeline(
        self,
        records: list[AccessRecord],
        patient_ids: Optional[list[str]] = None
    ) -> list[TimelineEvent]:
        """
        构建多个患者的时间线（合并）

        Args:
            records: 所有访问记录
            patient_ids: 要筛选的患者ID列表，None表示全部

        Returns:
            TimelineEvent列表，按时间排序
        """
        if patient_ids:
            filtered_records = [r for r in records if r.patient_id in patient_ids]
        else:
            filtered_records = records

        # 按时间排序
        sorted_records = sorted(filtered_records, key=lambda r: r.timestamp)

        timeline = []
        for record in sorted_records:
            event = TimelineEvent(
                timestamp=record.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                institution_name=record.institution_name,
                access_type=record.access_type,
                data_scope=record.data_scope or '',
                is_anomaly=self._is_anomaly(record),
                record_id=record.record_id,
                patient_id=record.patient_id,
                institution_id=record.institution_id,
                remarks=record.remarks
            )
            timeline.append(event)

        return timeline


def export_timeline_json(timeline: list[TimelineEvent], path: str) -> None:
    """
    导出时间线为JSON格式

    Args:
        timeline: TimelineEvent列表
        path: 输出文件路径
    """
    export_data = [event.to_dict() for event in timeline]

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, ensure_ascii=False, indent=2)


def export_timeline_csv(timeline: list[TimelineEvent], path: str) -> None:
    """
    导出时间线为CSV格式

    Args:
        timeline: TimelineEvent列表
        path: 输出文件路径
    """
    if not timeline:
        return

    Path(path).parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        'timestamp', 'institution_name', 'access_type', 'data_scope',
        'is_anomaly', 'record_id', 'patient_id', 'institution_id', 'remarks'
    ]

    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for event in timeline:
            writer.writerow(event.to_dict())


def sort_timeline_by_time(timeline: list[TimelineEvent], descending: bool = False) -> list[TimelineEvent]:
    """按时间排序时间线"""
    return sorted(timeline, key=lambda e: e.timestamp, reverse=descending)


def filter_timeline_by_date_range(
    timeline: list[TimelineEvent],
    start_date: str,
    end_date: str
) -> list[TimelineEvent]:
    """按日期范围筛选时间线"""
    start = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")

    result = []
    for event in timeline:
        event_time = datetime.strptime(event.timestamp, "%Y-%m-%d %H:%M:%S")
        if start <= event_time <= end:
            result.append(event)
    return result


def get_anomaly_timeline_events(timeline: list[TimelineEvent]) -> list[TimelineEvent]:
    """获取异常事件"""
    return [e for e in timeline if e.is_anomaly]