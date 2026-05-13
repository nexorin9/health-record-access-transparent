"""患者维度日志聚合引擎"""
from datetime import datetime
from typing import Optional

from src.models.access_log_models import HealthCardAccessLog, AccessRecord, PatientProfile


class PatientAggregator:
    """按患者维度聚合访问日志"""

    @staticmethod
    def aggregate_by_patient(
        records: list[AccessRecord],
        profiles: Optional[list[PatientProfile]] = None
    ) -> dict[str, HealthCardAccessLog]:
        """
        将访问记录按患者ID聚合

        Args:
            records: 访问记录列表
            profiles: 患者档案列表（可选）

        Returns:
            dict[patient_id, HealthCardAccessLog]
        """
        patient_logs: dict[str, HealthCardAccessLog] = {}

        # 构建患者档案映射
        profile_map = {}
        if profiles:
            profile_map = {p.patient_id: p for p in profiles}

        for record in records:
            patient_id = record.patient_id

            if patient_id not in patient_logs:
                patient_logs[patient_id] = HealthCardAccessLog(
                    patient_id=patient_id,
                    records=[],
                    total_count=0,
                    institutions=[]
                )

            patient_logs[patient_id].add_record(record)

        return patient_logs

    @staticmethod
    def get_patient_summary(log: HealthCardAccessLog) -> dict:
        """
        获取患者访问日志摘要

        Args:
            log: 患者健康卡访问日志

        Returns:
            dict containing:
                - patient_id: str
                - total_access_count: int
                - institution_count: int
                - first_access_time: Optional[datetime]
                - last_access_time: Optional[datetime]
                - data_scope_distribution: dict[str, int]
                - access_types: list[str]
        """
        first_time = log.get_first_access_time()
        last_time = log.get_last_access_time()

        # 获取访问类型分布
        access_types = list(set(r.access_type for r in log.records))

        return {
            "patient_id": log.patient_id,
            "total_access_count": log.get_record_count(),
            "institution_count": log.get_institution_count(),
            "first_access_time": first_time.strftime("%Y-%m-%d %H:%M:%S") if first_time else None,
            "last_access_time": last_time.strftime("%Y-%m-%d %H:%M:%S") if last_time else None,
            "data_scope_distribution": log.get_data_scope_distribution(),
            "access_types": sorted(access_types)
        }

    @staticmethod
    def sort_patients_by_access_count(
        patient_logs: dict[str, HealthCardAccessLog]
    ) -> list[tuple[str, HealthCardAccessLog]]:
        """
        按访问次数排序患者日志

        Args:
            patient_logs: 患者日志字典

        Returns:
            list of (patient_id, log) sorted by access count descending
        """
        sorted_list = sorted(
            patient_logs.items(),
            key=lambda x: x[1].get_record_count(),
            reverse=True
        )
        return sorted_list

    @staticmethod
    def get_top_accessed_patients(
        patient_logs: dict[str, HealthCardAccessLog],
        n: int = 10
    ) -> list[tuple[str, HealthCardAccessLog]]:
        """
        获取访问次数最多的N个患者

        Args:
            patient_logs: 患者日志字典
            n: 返回数量，默认10

        Returns:
            list of (patient_id, log) sorted by access count descending
        """
        sorted_patients = PatientAggregator.sort_patients_by_access_count(patient_logs)
        return sorted_patients[:n]

    @staticmethod
    def get_patients_by_institution(
        patient_logs: dict[str, HealthCardAccessLog],
        institution_id: str
    ) -> list[str]:
        """
        获取访问过指定机构的患者ID列表

        Args:
            patient_logs: 患者日志字典
            institution_id: 机构ID

        Returns:
            list of patient_ids
        """
        result = []
        for patient_id, log in patient_logs.items():
            if institution_id in log.institutions:
                result.append(patient_id)
        return result

    @staticmethod
    def filter_patients_by_time_range(
        patient_logs: dict[str, HealthCardAccessLog],
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> dict[str, HealthCardAccessLog]:
        """
        按时间范围筛选患者日志

        Args:
            patient_logs: 患者日志字典
            start_time: 开始时间
            end_time: 结束时间

        Returns:
            筛选后的患者日志字典
        """
        result = {}

        for patient_id, log in patient_logs.items():
            filtered_records = []

            for record in log.records:
                if start_time and record.timestamp < start_time:
                    continue
                if end_time and record.timestamp > end_time:
                    continue
                filtered_records.append(record)

            if filtered_records:
                filtered_log = HealthCardAccessLog(
                    patient_id=patient_id,
                    records=filtered_records,
                    total_count=len(filtered_records),
                    institutions=list(set(r.institution_id for r in filtered_records))
                )
                result[patient_id] = filtered_log

        return result


def get_patient_summary(log: HealthCardAccessLog) -> dict:
    """快捷函数：获取患者访问日志摘要"""
    return PatientAggregator.get_patient_summary(log)


def sort_patients_by_access_count(patient_logs: dict[str, HealthCardAccessLog]) -> list:
    """快捷函数：按访问次数排序"""
    return PatientAggregator.sort_patients_by_access_count(patient_logs)


def get_top_accessed_patients(patient_logs: dict[str, HealthCardAccessLog], n: int = 10) -> list:
    """快捷函数：获取访问次数最多的N个患者"""
    return PatientAggregator.get_top_accessed_patients(patient_logs, n)