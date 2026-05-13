"""异常检测规则定义"""
from dataclasses import dataclass
from datetime import datetime, time
from typing import Optional


# 敏感科室列表（用于跨法人敏感科室检测）
SENSITIVE_DEPARTMENTS = ["精神科", "心理科", "传染科", "艾滋病科", "戒毒科"]


@dataclass
class RuleResult:
    """规则检测结果"""
    rule_name: str
    record_id: str
    patient_id: str
    institution_id: str
    institution_name: str
    severity: str  # warn, error, info
    description: str
    timestamp: datetime
    details: Optional[dict] = None

    def to_dict(self) -> dict:
        return {
            "rule_name": self.rule_name,
            "record_id": self.record_id,
            "patient_id": self.patient_id,
            "institution_id": self.institution_id,
            "institution_name": self.institution_name,
            "severity": self.severity,
            "description": self.description,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "details": self.details,
        }


class AnomalyRule:
    """异常规则基类"""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    def detect(self, records) -> list[RuleResult]:
        """检测异常，返回结果列表"""
        raise NotImplementedError


class LateNightAccessRule(AnomalyRule):
    """深夜读取规则（23:00-06:00）"""

    def __init__(self, start_hour: int = 23, end_hour: int = 6):
        super().__init__(
            name="深夜访问检测",
            description="检测在深夜时间段（23:00-06:00）进行的健康卡访问"
        )
        self.start_hour = start_hour  # 23
        self.end_hour = end_hour  # 6

    def detect(self, records) -> list[RuleResult]:
        """检测深夜访问"""
        results = []
        for record in records:
            hour = record.timestamp.hour
            # 23:00-23:59 或 00:00-06:00
            if hour >= self.start_hour or hour < self.end_hour:
                results.append(RuleResult(
                    rule_name=self.name,
                    record_id=record.record_id,
                    patient_id=record.patient_id,
                    institution_id=record.institution_id,
                    institution_name=record.institution_name,
                    severity="warn",
                    description=f"深夜访问: {record.timestamp.strftime('%H:%M')}",
                    timestamp=record.timestamp,
                    details={"hour": hour, "access_type": record.access_type}
                ))
        return results


class SensitiveDepartmentCrossRegionRule(AnomalyRule):
    """跨法人敏感科室检测规则"""

    def __init__(self, sensitive_departments: list[str] = None):
        super().__init__(
            name="敏感科室跨法人检测",
            description="检测跨法人访问敏感科室（精神科、心理科等）的异常行为"
        )
        self.sensitive_departments = sensitive_departments or SENSITIVE_DEPARTMENTS

    def detect(self, records) -> list[RuleResult]:
        """检测跨法人敏感科室访问"""
        results = []

        # 按机构分组记录
        institution_records = {}
        for record in records:
            if record.institution_id not in institution_records:
                institution_records[record.institution_id] = []
            institution_records[record.institution_id].append(record)

        # 对每对机构检查是否存在患者同时被两机构访问敏感数据
        institution_ids = list(institution_records.keys())
        for i, inst_id_1 in enumerate(institution_ids):
            for inst_id_2 in institution_ids[i+1:]:
                # 检查两个机构是否有相同的敏感科室访问
                self._check_cross_region_sensitive(
                    institution_records[inst_id_1],
                    institution_records[inst_id_2],
                    results
                )

        return results

    def _check_cross_region_sensitive(
        self,
        records_1: list,
        records_2: list,
        results: list
    ):
        """检查两个机构间是否存在跨法人敏感科室访问"""
        # 获取两个机构涉及的敏感科室和患者
        patients_1 = set(r.patient_id for r in records_1)
        patients_2 = set(r.patient_id for r in records_2)
        common_patients = patients_1 & patients_2

        if not common_patients:
            return

        # 对每个共同患者检查敏感科室访问
        for patient_id in common_patients:
            patient_records_1 = [r for r in records_1 if r.patient_id == patient_id]
            patient_records_2 = [r for r in records_2 if r.patient_id == patient_id]

            # 收集敏感科室访问
            sensitive_1 = [r for r in patient_records_1 if self._is_sensitive(r.data_scope)]
            sensitive_2 = [r for r in patient_records_2 if r not in sensitive_1 and self._is_sensitive(r.data_scope)]

            if sensitive_1 and sensitive_2:
                # 找到跨法人敏感科室访问
                for r1 in sensitive_1:
                    results.append(RuleResult(
                        rule_name=self.name,
                        record_id=r1.record_id,
                        patient_id=patient_id,
                        institution_id=r1.institution_id,
                        institution_name=r1.institution_name,
                        severity="error",
                        description=f"跨法人敏感科室访问: {r1.data_scope}",
                        timestamp=r1.timestamp,
                        details={
                            "data_scope": r1.data_scope,
                            "other_institution_count": len(patient_records_2),
                        }
                    ))

    def _is_sensitive(self, data_scope: str) -> bool:
        """判断是否敏感科室数据"""
        for dept in self.sensitive_departments:
            if dept in data_scope:
                return True
        return False


class HighFrequencyAccessRule(AnomalyRule):
    """高频访问检测规则"""

    def __init__(self, daily_threshold: int = 10):
        super().__init__(
            name="高频访问检测",
            description=f"检测单患者单日访问次数超过阈值({daily_threshold}次)的行为"
        )
        self.daily_threshold = daily_threshold

    def detect(self, records) -> list[RuleResult]:
        """检测高频访问"""
        results = []

        # 按患者和日期分组
        from collections import defaultdict
        patient_date_records = defaultdict(list)

        for record in records:
            date_key = record.timestamp.date()
            patient_date_records[(record.patient_id, date_key)].append(record)

        # 检查每日访问次数
        for (patient_id, date), day_records in patient_date_records.items():
            if len(day_records) > self.daily_threshold:
                # 标记所有超阈值记录
                for record in day_records:
                    results.append(RuleResult(
                        rule_name=self.name,
                        record_id=record.record_id,
                        patient_id=patient_id,
                        institution_id=record.institution_id,
                        institution_name=record.institution_name,
                        severity="warn",
                        description=f"高频访问: 当日第{len(day_records)}次访问",
                        timestamp=record.timestamp,
                        details={
                            "daily_count": len(day_records),
                            "threshold": self.daily_threshold,
                            "date": str(date)
                        }
                    ))

        return results


def get_anomaly_summary(results: list[RuleResult]) -> dict:
    """生成异常检测摘要"""
    if not results:
        return {
            "total": 0,
            "by_severity": {"error": 0, "warn": 0, "info": 0},
            "by_rule": {},
            "by_institution": {},
            "by_patient": {},
        }

    summary = {
        "total": len(results),
        "by_severity": {"error": 0, "warn": 0, "info": 0},
        "by_rule": {},
        "by_institution": {},
        "by_patient": {},
    }

    for result in results:
        # 按严重程度统计
        summary["by_severity"][result.severity] = \
            summary["by_severity"].get(result.severity, 0) + 1

        # 按规则统计
        summary["by_rule"][result.rule_name] = \
            summary["by_rule"].get(result.rule_name, 0) + 1

        # 按机构统计
        summary["by_institution"][result.institution_name] = \
            summary["by_institution"].get(result.institution_name, 0) + 1

        # 按患者统计
        summary["by_patient"][result.patient_id] = \
            summary["by_patient"].get(result.patient_id, 0) + 1

    return summary