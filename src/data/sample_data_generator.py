"""模拟数据生成器 - 生成脱敏的健康卡访问日志测试数据"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

# 尝试导入项目模型（如果可用）
try:
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))
    from src.models.access_log_models import AccessRecord, Institution, PatientProfile
except ImportError:
    AccessRecord = None
    Institution = None
    PatientProfile = None


# 姓氏和名字池（中文）
SURNAMES = ["王", "李", "张", "刘", "陈", "杨", "黄", "赵", "周", "吴", "徐", "孙", "马", "朱", "胡", "郭", "林", "何", "高", "罗"]
GIVEN_NAMES = ["伟", "芳", "娜", "敏", "静", "丽", "强", "磊", "军", "洋", "勇", "艳", "杰", "涛", "明", "超", "秀英", "华", "鑫", "宇"]


def random_name() -> str:
    """生成随机中文姓名"""
    return random.choice(SURNAMES) + random.choice(GIVEN_NAMES)


def random_date(start: datetime, end: datetime) -> datetime:
    """生成随机日期"""
    delta = end - start
    random_seconds = random.randint(0, int(delta.total_seconds()))
    return start + timedelta(seconds=random_seconds)


class SampleDataGenerator:
    """模拟数据生成器"""

    # 敏感科室列表
    SENSITIVE_DEPARTMENTS = ["精神科", "传染科", "性病科", "艾滋病咨询", "心理科"]

    # 数据类型
    DATA_SCOPES = [
        "病历首页", "门诊病历", "住院病历", "检验报告", "影像报告",
        "超声报告", "心电图", "处方", "诊断证明", "手术记录",
        "出院小结", "体检报告", "病理报告", "基因检测"
    ]

    # 访问类型
    ACCESS_TYPES = ["读取", "修改", "查询"]

    def __init__(self, seed: Optional[int] = 42):
        """初始化生成器

        Args:
            seed: 随机种子，用于复现
        """
        random.seed(seed)
        self.data_dir = Path(__file__).parent

    def generate_patient_profiles(self, n: int = 50) -> list[PatientProfile]:
        """生成患者基础信息

        Args:
            n: 生成患者数量

        Returns:
            患者Profile列表
        """
        patients = []
        start_date = datetime(2020, 1, 1)
        end_date = datetime(2024, 12, 31)

        for i in range(1, n + 1):
            patient_id = f"P{i:03d}"
            name = random_name()
            region = random.choice(["北京", "上海", "广州", "深圳", "杭州", "成都", "武汉", "西安"])
            card_number = f"健康卡{patient_id}{random.randint(100000, 999999)}"
            enrollment_date = random_date(start_date, end_date)

            if PatientProfile:
                patient = PatientProfile(
                    patient_id=patient_id,
                    name=name,
                    region=region,
                    card_number=card_number,
                    enrollment_date=enrollment_date
                )
            else:
                patient = {
                    "patient_id": patient_id,
                    "name": name,
                    "region": region,
                    "card_number": card_number,
                    "enrollment_date": enrollment_date
                }
            patients.append(patient)

        return patients

    def generate_institutions(self) -> list[Institution]:
        """生成医疗机构信息

        Returns:
            医疗机构列表（3家三甲、5家基层、2家专科）
        """
        institutions = []

        # 三甲医院
        top_hospitals = [
            {"id": "I001", "name": "北京协和医院", "region": "北京", "type": "三甲医院"},
            {"id": "I002", "name": "复旦大学附属中山医院", "region": "上海", "type": "三甲医院"},
            {"id": "I003", "name": "广州医科大学附属第一医院", "region": "广州", "type": "三甲医院"},
        ]

        # 基层医疗机构
        primary_clinics = [
            {"id": "I004", "name": "朝阳区社区卫生服务中心", "region": "北京", "type": "基层医疗机构"},
            {"id": "I005", "name": "徐汇区华泾社区卫生服务站", "region": "上海", "type": "基层医疗机构"},
            {"id": "I006", "name": "天河区员村社区卫生服务中心", "region": "广州", "type": "基层医疗机构"},
            {"id": "I007", "name": "西湖区文新街道社区卫生服务中心", "region": "杭州", "type": "基层医疗机构"},
            {"id": "I008", "name": "武侯区玉林社区卫生服务中心", "region": "成都", "type": "基层医疗机构"},
        ]

        # 专科医院
        specialty_hospitals = [
            {"id": "I009", "name": "北京安定医院", "region": "北京", "type": "专科医院", "sensitive": True},
            {"id": "I010", "name": "上海市精神卫生中心", "region": "上海", "type": "专科医院", "sensitive": True},
        ]

        all_institutions = top_hospitals + primary_clinics + specialty_hospitals

        for inst_data in all_institutions:
            is_medical_alliance = inst_data["type"] in ["三甲医院", "专科医院"] or random.random() > 0.5

            if Institution:
                institution = Institution(
                    institution_id=inst_data["id"],
                    name=inst_data["name"],
                    type=inst_data["type"],
                    region=inst_data["region"],
                    is_medical_alliance_member=is_medical_alliance
                )
            else:
                institution = {
                    "institution_id": inst_data["id"],
                    "name": inst_data["name"],
                    "type": inst_data["type"],
                    "region": inst_data["region"],
                    "is_medical_alliance_member": is_medical_alliance
                }
            institutions.append(institution)

        return institutions

    def generate_access_records(
        self,
        patients: list,
        institutions: list,
        num_records: int = 500
    ) -> list[AccessRecord]:
        """生成访问日志记录

        Args:
            patients: 患者列表
            institutions: 机构列表
            num_records: 生成记录数

        Returns:
            访问记录列表
        """
        records = []
        base_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 12, 31)

        # 正常记录比例: 80%
        normal_count = int(num_records * 0.8)
        # 异常记录比例: 20%
        anomaly_count = num_records - normal_count

        record_id = 1

        # 生成正常记录
        for _ in range(normal_count):
            patient = random.choice(patients)
            institution = random.choice(institutions)
            timestamp = random_date(base_date, end_date)
            data_scope = random.choice(self.DATA_SCOPES)
            access_type = random.choices(
                self.ACCESS_TYPES,
                weights=[0.85, 0.05, 0.10]  # 读取为主
            )[0]
            encounter_id = f"ENC{random.randint(10000, 99999)}"

            if AccessRecord:
                record = AccessRecord(
                    record_id=f"R{record_id:05d}",
                    patient_id=patient.patient_id if hasattr(patient, 'patient_id') else patient['patient_id'],
                    card_number=patient.card_number if hasattr(patient, 'card_number') else patient['card_number'],
                    institution_id=institution.institution_id if hasattr(institution, 'institution_id') else institution['institution_id'],
                    institution_name=institution.name if hasattr(institution, 'name') else institution['name'],
                    access_type=access_type,
                    data_scope=data_scope,
                    timestamp=timestamp,
                    related_encounter_id=encounter_id,
                    remarks=None
                )
            else:
                record = {
                    "record_id": f"R{record_id:05d}",
                    "patient_id": patient["patient_id"],
                    "card_number": patient["card_number"],
                    "institution_id": institution["institution_id"],
                    "institution_name": institution["name"],
                    "access_type": access_type,
                    "data_scope": data_scope,
                    "timestamp": timestamp,
                    "related_encounter_id": encounter_id,
                    "remarks": None
                }
            records.append(record)
            record_id += 1

        # 生成异常记录

        # 1. 深夜大量读取 - 某个患者在深夜被同一机构频繁读取
        late_night_patients = random.sample(patients, 2)
        for patient in late_night_patients:
            institution = random.choice(institutions)
            # 连续3天晚上23:00-05:00的记录
            for night_offset in range(3):
                night_date = base_date + timedelta(days=random.randint(1, 300), hours=23)
                for _ in range(random.randint(5, 10)):
                    hour = random.randint(0, 5) if night_offset > 0 else 23
                    timestamp = night_date.replace(hour=hour, minute=random.randint(0, 59))
                    if timestamp > end_date:
                        timestamp = end_date

                    if AccessRecord:
                        record = AccessRecord(
                            record_id=f"R{record_id:05d}",
                            patient_id=patient.patient_id if hasattr(patient, 'patient_id') else patient['patient_id'],
                            card_number=patient.card_number if hasattr(patient, 'card_number') else patient['card_number'],
                            institution_id=institution.institution_id if hasattr(institution, 'institution_id') else institution['institution_id'],
                            institution_name=institution.name if hasattr(institution, 'name') else institution['name'],
                            access_type="读取",
                            data_scope=random.choice(self.DATA_SCOPES),
                            timestamp=timestamp,
                            related_encounter_id=f"ENC{random.randint(10000, 99999)}",
                            remarks="深夜异常访问"
                        )
                    else:
                        record = {
                            "record_id": f"R{record_id:05d}",
                            "patient_id": patient["patient_id"],
                            "card_number": patient["card_number"],
                            "institution_id": institution["institution_id"],
                            "institution_name": institution["name"],
                            "access_type": "读取",
                            "data_scope": random.choice(self.DATA_SCOPES),
                            "timestamp": timestamp,
                            "related_encounter_id": f"ENC{random.randint(10000, 99999)}",
                            "remarks": "深夜异常访问"
                        }
                    records.append(record)
                    record_id += 1

        # 2. 跨法人敏感科室读取 - 精神病患者数据被跨区域读取
        sensitive_institutions = [i for i in institutions
                                  if (hasattr(i, 'name') and "精神" in i.name) or
                                     (isinstance(i, dict) and "精神" in i.get('name', ''))]
        if sensitive_institutions:
            # 选取几个患者，标记为精神科就诊
            psychiatric_patients = random.sample(patients, 3)
            for patient in psychiatric_patients:
                # 该患者在精神科就诊
                psy_institution = sensitive_institutions[0]
                psy_date = random_date(base_date, end_date)

                if AccessRecord:
                    psy_record = AccessRecord(
                        record_id=f"R{record_id:05d}",
                        patient_id=patient.patient_id if hasattr(patient, 'patient_id') else patient['patient_id'],
                        card_number=patient.card_number if hasattr(patient, 'card_number') else patient['card_number'],
                        institution_id=psy_institution.institution_id if hasattr(psy_institution, 'institution_id') else psy_institution['institution_id'],
                        institution_name=psy_institution.name if hasattr(psy_institution, 'name') else psy_institution['name'],
                        access_type="读取",
                        data_scope="病历首页",
                        timestamp=psy_date,
                        related_encounter_id=f"ENC{random.randint(10000, 99999)}",
                        remarks="精神科就诊记录"
                    )
                else:
                    psy_record = {
                        "record_id": f"R{record_id:05d}",
                        "patient_id": patient["patient_id"],
                        "card_number": patient["card_number"],
                        "institution_id": psy_institution["institution_id"],
                        "institution_name": psy_institution["name"],
                        "access_type": "读取",
                        "data_scope": "病历首页",
                        "timestamp": psy_date,
                        "related_encounter_id": f"ENC{random.randint(10000, 99999)}",
                        "remarks": "精神科就诊记录"
                    }
                records.append(psy_record)
                record_id += 1

                # 然后被另一家非医联体的机构读取
                other_institution = random.choice([i for i in institutions if i != psy_institution])
                read_date = psy_date + timedelta(days=random.randint(1, 7))

                if AccessRecord:
                    cross_record = AccessRecord(
                        record_id=f"R{record_id:05d}",
                        patient_id=patient.patient_id if hasattr(patient, 'patient_id') else patient['patient_id'],
                        card_number=patient.card_number if hasattr(patient, 'card_number') else patient['card_number'],
                        institution_id=other_institution.institution_id if hasattr(other_institution, 'institution_id') else other_institution['institution_id'],
                        institution_name=other_institution.name if hasattr(other_institution, 'name') else other_institution['name'],
                        access_type="读取",
                        data_scope="病历首页",
                        timestamp=read_date,
                        related_encounter_id=f"ENC{random.randint(10000, 99999)}",
                        remarks="跨法人敏感科室数据读取"
                    )
                else:
                    cross_record = {
                        "record_id": f"R{record_id:05d}",
                        "patient_id": patient["patient_id"],
                        "card_number": patient["card_number"],
                        "institution_id": other_institution["institution_id"],
                        "institution_name": other_institution["name"],
                        "access_type": "读取",
                        "data_scope": "病历首页",
                        "timestamp": read_date,
                        "related_encounter_id": f"ENC{random.randint(10000, 99999)}",
                        "remarks": "跨法人敏感科室数据读取"
                    }
                records.append(cross_record)
                record_id += 1

        # 3. 高频访问 - 单患者单日访问次数异常
        high_freq_patients = random.sample(patients, 3)
        for patient in high_freq_patients:
            high_freq_date = random_date(base_date, end_date)
            institution = random.choice(institutions)
            # 单日20+次访问
            for _ in range(random.randint(20, 30)):
                timestamp = high_freq_date + timedelta(
                    hours=random.randint(8, 18),
                    minutes=random.randint(0, 59)
                )
                if timestamp > end_date:
                    timestamp = end_date

                if AccessRecord:
                    record = AccessRecord(
                        record_id=f"R{record_id:05d}",
                        patient_id=patient.patient_id if hasattr(patient, 'patient_id') else patient['patient_id'],
                        card_number=patient.card_number if hasattr(patient, 'card_number') else patient['card_number'],
                        institution_id=institution.institution_id if hasattr(institution, 'institution_id') else institution['institution_id'],
                        institution_name=institution.name if hasattr(institution, 'name') else institution['name'],
                        access_type=random.choice(["读取", "查询"]),
                        data_scope=random.choice(self.DATA_SCOPES),
                        timestamp=timestamp,
                        related_encounter_id=f"ENC{random.randint(10000, 99999)}",
                        remarks="高频访问异常"
                    )
                else:
                    record = {
                        "record_id": f"R{record_id:05d}",
                        "patient_id": patient["patient_id"],
                        "card_number": patient["card_number"],
                        "institution_id": institution["institution_id"],
                        "institution_name": institution["name"],
                        "access_type": random.choice(["读取", "查询"]),
                        "data_scope": random.choice(self.DATA_SCOPES),
                        "timestamp": timestamp,
                        "related_encounter_id": f"ENC{random.randint(10000, 99999)}",
                        "remarks": "高频访问异常"
                    }
                records.append(record)
                record_id += 1

        # 如果记录数不足，继续生成正常记录
        while len(records) < num_records:
            patient = random.choice(patients)
            institution = random.choice(institutions)
            timestamp = random_date(base_date, end_date)

            if AccessRecord:
                record = AccessRecord(
                    record_id=f"R{record_id:05d}",
                    patient_id=patient.patient_id if hasattr(patient, 'patient_id') else patient['patient_id'],
                    card_number=patient.card_number if hasattr(patient, 'card_number') else patient['card_number'],
                    institution_id=institution.institution_id if hasattr(institution, 'institution_id') else institution['institution_id'],
                    institution_name=institution.name if hasattr(institution, 'name') else institution['name'],
                    access_type="读取",
                    data_scope=random.choice(self.DATA_SCOPES),
                    timestamp=timestamp,
                    related_encounter_id=f"ENC{random.randint(10000, 99999)}",
                    remarks=None
                )
            else:
                record = {
                    "record_id": f"R{record_id:05d}",
                    "patient_id": patient["patient_id"],
                    "card_number": patient["card_number"],
                    "institution_id": institution["institution_id"],
                    "institution_name": institution["name"],
                    "access_type": "读取",
                    "data_scope": random.choice(self.DATA_SCOPES),
                    "timestamp": timestamp,
                    "related_encounter_id": f"ENC{random.randint(10000, 99999)}",
                    "remarks": None
                }
            records.append(record)
            record_id += 1

        # 按时间排序
        records.sort(key=lambda r: r.timestamp if hasattr(r, 'timestamp') else r['timestamp'])

        return records[:num_records]

    def save_to_csv(self, records: list, institutions: list) -> None:
        """保存数据到CSV文件

        Args:
            records: 访问记录列表
            institutions: 机构列表
        """
        data_dir = self.data_dir

        # 保存机构信息
        institutions_csv = data_dir / "institutions.csv"
        with open(institutions_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["institution_id", "name", "type", "region", "is_medical_alliance_member"])
            for inst in institutions:
                if hasattr(inst, '__dict__'):
                    writer.writerow([
                        inst.institution_id,
                        inst.name,
                        inst.type,
                        inst.region,
                        inst.is_medical_alliance_member
                    ])
                else:
                    writer.writerow([
                        inst["institution_id"],
                        inst["name"],
                        inst["type"],
                        inst["region"],
                        inst["is_medical_alliance_member"]
                    ])
        print(f"机构数据已保存到: {institutions_csv}")

        # 保存访问记录
        records_csv = data_dir / "access_records.csv"
        with open(records_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                "record_id", "patient_id", "card_number", "institution_id",
                "institution_name", "access_type", "data_scope", "timestamp",
                "related_encounter_id", "remarks"
            ])
            for record in records:
                if hasattr(record, '__dict__'):
                    writer.writerow([
                        record.record_id,
                        record.patient_id,
                        record.card_number,
                        record.institution_id,
                        record.institution_name,
                        record.access_type,
                        record.data_scope,
                        record.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                        record.related_encounter_id or "",
                        record.remarks or ""
                    ])
                else:
                    ts = record["timestamp"]
                    if isinstance(ts, datetime):
                        ts_str = ts.strftime("%Y-%m-%d %H:%M:%S")
                    else:
                        ts_str = str(ts)
                    writer.writerow([
                        record["record_id"],
                        record["patient_id"],
                        record["card_number"],
                        record["institution_id"],
                        record["institution_name"],
                        record["access_type"],
                        record["data_scope"],
                        ts_str,
                        record.get("related_encounter_id", "") or "",
                        record.get("remarks", "") or ""
                    ])
        print(f"访问记录已保存到: {records_csv}")


def main():
    """主函数 - 生成所有模拟数据"""
    print("=" * 60)
    print("健康档案访问日志 - 模拟数据生成器")
    print("=" * 60)

    generator = SampleDataGenerator(seed=42)

    # 生成患者信息
    print("\n[1/3] 生成患者基础信息 (n=50)...")
    patients = generator.generate_patient_profiles(n=50)
    print(f"  生成 {len(patients)} 条患者记录")

    # 生成机构信息
    print("\n[2/3] 生成医疗机构信息...")
    institutions = generator.generate_institutions()
    print(f"  生成 {len(institutions)} 条机构记录")
    for inst in institutions:
        if hasattr(inst, 'name'):
            print(f"    - {inst.name} ({inst.type})")
        else:
            print(f"    - {inst['name']} ({inst['type']})")

    # 生成访问记录
    print("\n[3/3] 生成访问日志记录 (n=500)...")
    records = generator.generate_access_records(patients, institutions, num_records=500)
    print(f"  生成 {len(records)} 条访问记录")

    # 统计异常记录
    anomaly_count = sum(1 for r in records if (hasattr(r, 'remarks') and r.remarks) or (isinstance(r, dict) and r.get('remarks')))
    print(f"  其中异常记录: {anomaly_count} 条")

    # 保存到CSV
    print("\n保存数据到CSV文件...")
    generator.save_to_csv(records, institutions)

    print("\n" + "=" * 60)
    print("数据生成完成!")
    print("=" * 60)

    # 打印数据文件位置提示
    data_dir = Path(__file__).parent
    print(f"\n数据文件位置:")
    print(f"  - {data_dir / 'institutions.csv'}")
    print(f"  - {data_dir / 'access_records.csv'}")


if __name__ == "__main__":
    main()
