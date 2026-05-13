"""异常检测规则引擎"""
from typing import Optional
from ..models.access_log_models import AccessRecord
from .rules import (
    AnomalyRule,
    RuleResult,
    LateNightAccessRule,
    SensitiveDepartmentCrossRegionRule,
    HighFrequencyAccessRule,
    get_anomaly_summary,
)


class AnomalyRuleEngine:
    """异常检测规则引擎"""

    def __init__(self, rules: list[AnomalyRule] = None):
        """
        初始化规则引擎

        Args:
            rules: 异常检测规则列表，如果为None则使用默认规则
        """
        if rules is None:
            self.rules = [
                LateNightAccessRule(),
                SensitiveDepartmentCrossRegionRule(),
                HighFrequencyAccessRule(daily_threshold=10),
            ]
        else:
            self.rules = rules

    def add_rule(self, rule: AnomalyRule) -> None:
        """添加检测规则"""
        self.rules.append(rule)

    def remove_rule(self, rule_name: str) -> bool:
        """移除指定名称的规则"""
        for i, rule in enumerate(self.rules):
            if rule.name == rule_name:
                self.rules.pop(i)
                return True
        return False

    def run_all_rules(self, records: list[AccessRecord]) -> list[RuleResult]:
        """
        对所有记录运行全部规则

        Args:
            records: 访问记录列表

        Returns:
            所有规则检测到的异常结果列表
        """
        all_results = []

        for rule in self.rules:
            try:
                results = rule.detect(records)
                all_results.extend(results)
            except Exception as e:
                # 单条规则失败不影响其他规则
                print(f"规则 {rule.name} 执行失败: {e}")

        # 按时间排序
        all_results.sort(key=lambda x: x.timestamp)
        return all_results

    def run_rule(self, rule_name: str, records: list[AccessRecord]) -> list[RuleResult]:
        """
        运行指定名称的规则

        Args:
            rule_name: 规则名称
            records: 访问记录列表

        Returns:
            该规则检测到的异常结果列表
        """
        for rule in self.rules:
            if rule.name == rule_name:
                return rule.detect(records)
        return []

    def get_available_rules(self) -> list[str]:
        """获取所有可用规则名称"""
        return [rule.name for rule in self.rules]

    def get_summary(self, results: list[RuleResult]) -> dict:
        """
        生成异常检测摘要

        Args:
            results: 异常检测结果列表

        Returns:
            摘要字典
        """
        return get_anomaly_summary(results)