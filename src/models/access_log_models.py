"""健康卡访问日志数据模型"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class AccessRecord:
    """单条健康卡访问记录"""
    record_id: str
    patient_id: str
    card_number: str
    institution_id: str
    institution_name: str
    access_type: str  # 读取/修改/查询
    data_scope: str  # 病历首页/检验报告/影像报告/处方等
    timestamp: datetime
    related_encounter_id: Optional[str] = None  # 就诊ID
    remarks: Optional[str] = None

    def __str__(self) -> str:
        return f"[{self.timestamp.strftime('%Y-%m-%d %H:%M')}] {self.institution_name} - {self.access_type} {self.data_scope}"


@dataclass
class Institution:
    """医疗机构信息"""
    institution_id: str
    name: str
    type: str  # 三甲医院/基层医疗机构/专科医院
    region: str
    is_medical_alliance_member: bool = False  # 是否医联体成员

    def __str__(self) -> str:
        return f"{self.name}({self.type})"


@dataclass
class PatientProfile:
    """患者基础信息"""
    patient_id: str
    name: str
    region: str
    card_number: str
    enrollment_date: datetime

    def __str__(self) -> str:
        return f"{self.name}(ID: {self.patient_id})"


@dataclass
class HealthCardAccessLog:
    """患者健康卡访问日志聚合"""
    patient_id: str
    records: list[AccessRecord] = field(default_factory=list)
    total_count: int = 0
    institutions: list[str] = field(default_factory=list)

    def add_record(self, record: AccessRecord) -> None:
        """添加访问记录"""
        self.records.append(record)
        self.total_count = len(self.records)
        if record.institution_id not in self.institutions:
            self.institutions.append(record.institution_id)

    def get_record_count(self) -> int:
        """获取访问记录总数"""
        return len(self.records)

    def get_institution_count(self) -> int:
        """获取涉及机构数"""
        return len(self.institutions)

    def get_first_access_time(self) -> Optional[datetime]:
        """获取首次访问时间"""
        if not self.records:
            return None
        return min(r.timestamp for r in self.records)

    def get_last_access_time(self) -> Optional[datetime]:
        """获取末次访问时间"""
        if not self.records:
            return None
        return max(r.timestamp for r in self.records)

    def get_data_scope_distribution(self) -> dict[str, int]:
        """获取数据类型分布"""
        distribution = {}
        for record in self.records:
            distribution[record.data_scope] = distribution.get(record.data_scope, 0) + 1
        return distribution