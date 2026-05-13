"""CSV数据加载器 - 从CSV/JSON文件加载健康卡访问日志数据"""
import csv
from datetime import datetime
from pathlib import Path
from typing import Optional

# 导入项目模型
from ..models.access_log_models import AccessRecord, Institution, PatientProfile


class CSVLoader:
    """CSV文件加载器"""

    @staticmethod
    def load_access_records(path: str) -> list[AccessRecord]:
        """加载访问记录CSV文件

        Args:
            path: CSV文件路径

        Returns:
            AccessRecord列表

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 数据格式错误
        """
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {path}")

        records = []
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # 解析时间戳
                timestamp_str = row.get('timestamp', '')
                try:
                    timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
                except ValueError:
                    try:
                        timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M')
                    except ValueError:
                        timestamp = datetime.now()

                record = AccessRecord(
                    record_id=row.get('record_id', ''),
                    patient_id=row.get('patient_id', ''),
                    card_number=row.get('card_number', ''),
                    institution_id=row.get('institution_id', ''),
                    institution_name=row.get('institution_name', ''),
                    access_type=row.get('access_type', ''),
                    data_scope=row.get('data_scope', ''),
                    timestamp=timestamp,
                    related_encounter_id=row.get('related_encounter_id') or None,
                    remarks=row.get('remarks') or None
                )
                records.append(record)

        return records

    @staticmethod
    def load_institutions(path: str) -> list[Institution]:
        """加载医疗机构信息CSV文件

        Args:
            path: CSV文件路径

        Returns:
            Institution列表

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 数据格式错误
        """
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {path}")

        institutions = []
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # 解析布尔值
                is_member = row.get('is_medical_alliance_member', '').lower() in ('true', '1', 'yes')

                institution = Institution(
                    institution_id=row.get('institution_id', ''),
                    name=row.get('name', ''),
                    type=row.get('type', ''),
                    region=row.get('region', ''),
                    is_medical_alliance_member=is_member
                )
                institutions.append(institution)

        return institutions


class PatientProfileLoader:
    """患者信息加载器（当前版本未使用CSV存储患者信息）"""

    def __init__(self):
        """初始化加载器"""
        self.profiles: dict[str, PatientProfile] = {}

    def load_from_csv(self, path: str) -> list[PatientProfile]:
        """从CSV加载患者信息

        Args:
            path: CSV文件路径

        Returns:
            PatientProfile列表
        """
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {path}")

        profiles = []
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                enrollment_str = row.get('enrollment_date', '')
                try:
                    enrollment_date = datetime.strptime(enrollment_str, '%Y-%m-%d')
                except ValueError:
                    enrollment_date = datetime.now()

                profile = PatientProfile(
                    patient_id=row.get('patient_id', ''),
                    name=row.get('name', ''),
                    region=row.get('region', ''),
                    card_number=row.get('card_number', ''),
                    enrollment_date=enrollment_date
                )
                profiles.append(profile)
                self.profiles[profile.patient_id] = profile

        return profiles

    def get_profile(self, patient_id: str) -> Optional[PatientProfile]:
        """获取患者信息

        Args:
            patient_id: 患者ID

        Returns:
            PatientProfile或None
        """
        return self.profiles.get(patient_id)


class DataLoaderFacade:
    """数据加载器统一入口"""

    def __init__(self):
        """初始化facade"""
        self.csv_loader = CSVLoader()
        self.patient_loader = PatientProfileLoader()
        self._records: list[AccessRecord] = []
        self._institutions: list[Institution] = []
        self._patient_profiles: dict[str, PatientProfile] = {}

    def load_access_records(self, path: str) -> list[AccessRecord]:
        """加载访问记录

        Args:
            path: CSV文件路径

        Returns:
            AccessRecord列表
        """
        self._records = self.csv_loader.load_access_records(path)
        return self._records

    def load_institutions(self, path: str) -> list[Institution]:
        """加载机构信息

        Args:
            path: CSV文件路径

        Returns:
            Institution列表
        """
        self._institutions = self.csv_loader.load_institutions(path)
        return self._institutions

    def load_patient_profiles(self, path: str) -> list[PatientProfile]:
        """加载患者信息

        Args:
            path: CSV文件路径

        Returns:
            PatientProfile列表
        """
        profiles = self.patient_loader.load_from_csv(path)
        self._patient_profiles = {p.patient_id: p for p in profiles}
        return profiles

    def get_records(self) -> list[AccessRecord]:
        """获取已加载的访问记录"""
        return self._records

    def get_institutions(self) -> list[Institution]:
        """获取已加载的机构信息"""
        return self._institutions

    def get_patient_profile(self, patient_id: str) -> Optional[PatientProfile]:
        """获取患者信息"""
        return self._patient_profiles.get(patient_id)

    def validate(self) -> tuple[bool, list[str]]:
        """验证数据完整性

        Returns:
            (是否有效, 错误信息列表)
        """
        errors = []

        # 检查必填字段
        for i, record in enumerate(self._records):
            if not record.record_id:
                errors.append(f"记录 {i+1}: record_id 为空")
            if not record.patient_id:
                errors.append(f"记录 {i+1}: patient_id 为空")
            if not record.institution_id:
                errors.append(f"记录 {i+1}: institution_id 为空")

        # 检查时间格式
        for i, record in enumerate(self._records):
            if record.timestamp is None:
                errors.append(f"记录 {i+1}: timestamp 格式错误")

        return (len(errors) == 0, errors)