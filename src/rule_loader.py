"""规则加载器 - 从YAML文件加载规则定义"""
import yaml
from pathlib import Path
from typing import List, Optional, Dict, Any

from .anomaly.rules import AnomalyRule, RuleResult
from .models.access_log_models import AccessRecord


class RuleLoader:
    """规则加载器"""

    def __init__(self, rules_dir: str = "rules"):
        """初始化规则加载器

        Args:
            rules_dir: 规则文件目录
        """
        self.rules_dir = Path(rules_dir)
        self._loaded_rules: List[Dict[str, Any]] = []

    def load_all_rules(self) -> List[Dict[str, Any]]:
        """加载所有规则文件"""
        if not self.rules_dir.exists():
            return []

        rules = []
        for yaml_file in self.rules_dir.glob("*.yaml"):
            try:
                rule = self.load_rule_from_file(str(yaml_file))
                if rule:
                    rules.append(rule)
            except Exception as e:
                print(f"加载规则文件失败 {yaml_file}: {e}")

        self._loaded_rules = rules
        return rules

    def load_rule_from_file(self, file_path: str) -> Optional[Dict[str, Any]]:
        """从文件加载单个规则"""
        with open(file_path, 'r', encoding='utf-8') as f:
            rule_data = yaml.safe_load(f)

        if not rule_data:
            return None

        return rule_data

    def get_enabled_rules(self) -> List[Dict[str, Any]]:
        """获取所有启用的规则"""
        return [r for r in self._loaded_rules if r.get('enabled', True)]

    def get_rule_by_type(self, rule_type: str) -> Optional[Dict[str, Any]]:
        """根据类型获取规则"""
        for rule in self._loaded_rules:
            if rule.get('rule_type') == rule_type:
                return rule
        return None


class DynamicRuleEngine:
    """动态规则引擎 - 支持从YAML配置实例化规则"""

    def __init__(self, rules_dir: str = "rules"):
        self.rule_loader = RuleLoader(rules_dir)
        self.rule_loader.load_all_rules()

    def create_rule_from_config(self, config: Dict[str, Any]) -> Optional[AnomalyRule]:
        """根据配置创建规则实例

        Args:
            config: 规则配置字典

        Returns:
            规则实例，如果创建失败返回None
        """
        rule_type = config.get('rule_type')
        name = config.get('name', 'Unknown Rule')
        parameters = config.get('parameters', {})

        # 根据规则类型创建不同的规则实例
        if rule_type == 'late_night':
            return LateNightRuleFromConfig(
                name=name,
                start_hour=parameters.get('start_hour', 23),
                end_hour=parameters.get('end_hour', 6),
                severity=config.get('severity', 'warn'),
                message_template=config.get('message_template', '深夜访问: {time}')
            )
        elif rule_type == 'high_frequency':
            return HighFrequencyRuleFromConfig(
                name=name,
                daily_threshold=parameters.get('daily_threshold', 10),
                severity=config.get('severity', 'warn'),
                message_template=config.get('message_template', '高频访问: 当日第 {count} 次访问')
            )
        elif rule_type == 'sensitive_department_cross_region':
            return SensitiveDeptRuleFromConfig(
                name=name,
                sensitive_departments=parameters.get('sensitive_departments', []),
                severity=config.get('severity', 'warn'),
                message_template=config.get('message_template', '敏感科室访问')
            )

        return None

    def get_all_rules(self) -> List[AnomalyRule]:
        """获取所有规则实例"""
        rules = []
        for config in self.rule_loader.get_enabled_rules():
            rule = self.create_rule_from_config(config)
            if rule:
                rules.append(rule)
        return rules


class LateNightRuleFromConfig(AnomalyRule):
    """从配置生成的深夜规则"""

    def __init__(self, name: str, start_hour: int, end_hour: int, severity: str, message_template: str):
        super().__init__(
            name=name,
            description="从配置生成的深夜访问检测规则"
        )
        self.start_hour = start_hour
        self.end_hour = end_hour
        self.severity = severity
        self.message_template = message_template

    def detect(self, records) -> list[RuleResult]:
        results = []
        for record in records:
            hour = record.timestamp.hour
            is_late_night = (hour >= self.start_hour) or (hour < self.end_hour)
            if is_late_night:
                results.append(RuleResult(
                    rule_name=self.name,
                    record_id=record.record_id,
                    patient_id=record.patient_id,
                    institution_id=record.institution_id,
                    institution_name=record.institution_name,
                    severity=self.severity,
                    description=self.message_template.format(time=record.timestamp.strftime('%H:%M')),
                    timestamp=record.timestamp,
                    details={'hour': hour, 'start_hour': self.start_hour, 'end_hour': self.end_hour}
                ))
        return results


class HighFrequencyRuleFromConfig(AnomalyRule):
    """从配置生成的高频访问规则"""

    def __init__(self, name: str, daily_threshold: int, severity: str, message_template: str):
        super().__init__(
            name=name,
            description="从配置生成的高频访问检测规则"
        )
        self.daily_threshold = daily_threshold
        self.severity = severity
        self.message_template = message_template

    def detect(self, records) -> list[RuleResult]:
        from collections import defaultdict
        results = []

        # 按患者和日期分组
        patient_day_counts = defaultdict(lambda: defaultdict(int))
        for record in records:
            date_key = record.timestamp.date()
            patient_day_counts[record.patient_id][date_key] += 1

        # 检查超过阈值的
        for record in records:
            date_key = record.timestamp.date()
            count = patient_day_counts[record.patient_id][date_key]
            if count > self.daily_threshold:
                results.append(RuleResult(
                    rule_name=self.name,
                    record_id=record.record_id,
                    patient_id=record.patient_id,
                    institution_id=record.institution_id,
                    institution_name=record.institution_name,
                    severity=self.severity,
                    description=self.message_template.format(count=count),
                    timestamp=record.timestamp,
                    details={'daily_count': count, 'threshold': self.daily_threshold, 'date': str(date_key)}
                ))

        return results


class SensitiveDeptRuleFromConfig(AnomalyRule):
    """从配置生成的敏感科室规则"""

    def __init__(self, name: str, sensitive_departments: List[str], severity: str, message_template: str):
        super().__init__(
            name=name,
            description="从配置生成的敏感科室检测规则"
        )
        self.sensitive_departments = sensitive_departments
        self.severity = severity
        self.message_template = message_template

    def detect(self, records) -> list[RuleResult]:
        results = []
        for record in records:
            if record.data_scope in self.sensitive_departments:
                results.append(RuleResult(
                    rule_name=self.name,
                    record_id=record.record_id,
                    patient_id=record.patient_id,
                    institution_id=record.institution_id,
                    institution_name=record.institution_name,
                    severity=self.severity,
                    description=self.message_template.format(department=record.data_scope, institution=record.institution_name),
                    timestamp=record.timestamp,
                    details={'department': record.data_scope, 'institution': record.institution_name}
                ))
        return results