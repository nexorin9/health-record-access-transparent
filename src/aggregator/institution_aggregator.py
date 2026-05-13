"""机构维度日志聚合引擎"""
from datetime import datetime
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AccessStats:
    """机构访问统计数据"""
    institution_id: str
    institution_name: str
    access_count: int = 0
    patient_count: int = 0
    first_access: Optional[datetime] = None
    last_access: Optional[datetime] = None
    access_types: list[str] = field(default_factory=list)

    def add_access(self, patient_id: str, timestamp: datetime, access_type: str) -> None:
        """添加一条访问记录"""
        self.access_count += 1
        if timestamp:
            if self.first_access is None or timestamp < self.first_access:
                self.first_access = timestamp
            if self.last_access is None or timestamp > self.last_access:
                self.last_access = timestamp
        if access_type and access_type not in self.access_types:
            self.access_types.append(access_type)

    def get_patient_ids(self) -> set:
        """获取访问过的患者ID集合（需要外部记录）"""
        return set()


class InstitutionAggregator:
    """按机构维度聚合访问日志"""

    @staticmethod
    def aggregate_by_institution(records: list, institutions_map: dict = None) -> dict[str, AccessStats]:
        """
        将访问记录按机构ID聚合

        Args:
            records: 访问记录列表
            institutions_map: 机构ID到机构信息的映射（可选）

        Returns:
            dict[institution_id, AccessStats]
        """
        institution_stats: dict[str, AccessStats] = {}

        for record in records:
            institution_id = record.institution_id

            if institution_id not in institution_stats:
                institution_name = record.institution_name
                if institutions_map and institution_id in institutions_map:
                    institution_name = institutions_map[institution_id].name

                institution_stats[institution_id] = AccessStats(
                    institution_id=institution_id,
                    institution_name=institution_name
                )

            institution_stats[institution_id].add_access(
                patient_id=record.patient_id,
                timestamp=record.timestamp,
                access_type=record.access_type
            )

        return institution_stats

    @staticmethod
    def calculate_patient_counts(
        institution_stats: dict[str, AccessStats],
        records: list
    ) -> dict[str, AccessStats]:
        """
        计算每个机构的患者数（需要回溯记录）

        Args:
            institution_stats: 机构统计数据
            records: 原始记录列表

        Returns:
            更新后的 institution_stats
        """
        # 构建机构->患者集合的映射
        institution_patients: dict[str, set] = {}

        for record in records:
            inst_id = record.institution_id
            if inst_id not in institution_patients:
                institution_patients[inst_id] = set()
            institution_patients[inst_id].add(record.patient_id)

        # 更新统计
        for inst_id, patients in institution_patients.items():
            if inst_id in institution_stats:
                institution_stats[inst_id].patient_count = len(patients)

        return institution_stats

    @staticmethod
    def get_institution_summary(stats: AccessStats) -> str:
        """
        获取机构统计摘要

        Args:
            stats: 机构统计数据

        Returns:
            str: 摘要信息
        """
        first_str = stats.first_access.strftime("%Y-%m-%d %H:%M") if stats.first_access else "无"
        last_str = stats.last_access.strftime("%Y-%m-%d %H:%M") if stats.last_access else "无"
        access_types_str = ", ".join(sorted(stats.access_types)) if stats.access_types else "无"

        return (
            f"机构: {stats.institution_name}\n"
            f"  访问次数: {stats.access_count}\n"
            f"  患者人数: {stats.patient_count}\n"
            f"  首次访问: {first_str}\n"
            f" 末次访问: {last_str}\n"
            f"  访问类型: {access_types_str}"
        )

    @staticmethod
    def sort_institutions_by_count(
        institution_stats: dict[str, AccessStats]
    ) -> list[tuple[str, AccessStats]]:
        """
        按访问次数排序机构统计

        Args:
            institution_stats: 机构统计字典

        Returns:
            list of (institution_id, stats) sorted by access_count descending
        """
        sorted_list = sorted(
            institution_stats.items(),
            key=lambda x: x[1].access_count,
            reverse=True
        )
        return sorted_list

    @staticmethod
    def detect_high_frequency_institutions(
        institution_stats: dict[str, AccessStats],
        threshold: int = 100
    ) -> list[tuple[str, AccessStats]]:
        """
        检测高频访问机构

        Args:
            institution_stats: 机构统计字典
            threshold: 访问次数阈值，默认100

        Returns:
            访问次数超过阈值的机构列表
        """
        high_freq = []
        for inst_id, stats in institution_stats.items():
            if stats.access_count > threshold:
                high_freq.append((inst_id, stats))

        # 按访问次数降序排列
        high_freq.sort(key=lambda x: x[1].access_count, reverse=True)
        return high_freq

    @staticmethod
    def get_institution_type_distribution(
        institution_stats: dict[str, AccessStats]
    ) -> dict[str, int]:
        """
        获取机构类型分布（如果有类型信息）

        Returns:
            dict[type, count]
        """
        # 简单实现，实际可能需要结合Institution数据
        return {}


def get_institution_summary(stats: AccessStats) -> str:
    """快捷函数：获取机构统计摘要"""
    return InstitutionAggregator.get_institution_summary(stats)


def sort_institutions_by_count(institution_stats: dict[str, AccessStats]) -> list:
    """快捷函数：按访问次数排序"""
    return InstitutionAggregator.sort_institutions_by_count(institution_stats)


def detect_high_frequency_institutions(institution_stats: dict[str, AccessStats], threshold: int = 100) -> list:
    """快捷函数：检测高频访问机构"""
    return InstitutionAggregator.detect_high_frequency_institutions(institution_stats, threshold)