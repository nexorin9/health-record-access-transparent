"""数据导出模块 - 支持CSV/JSON格式导出"""
import csv
import json
from pathlib import Path
from typing import Optional

from ..models.access_log_models import HealthCardAccessLog, AccessRecord
from ..anomaly.rules import RuleResult


def export_patient_log_to_csv(patient_log: HealthCardAccessLog, path: str) -> None:
    """导出患者访问记录为CSV格式

    Args:
        patient_log: 患者访问日志
        path: 输出文件路径
    """
    filepath = Path(path)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        # 写入表头
        writer.writerow([
            '记录ID', '患者ID', '卡号', '机构ID', '机构名称',
            '访问类型', '数据范围', '时间戳', '关联就诊ID', '备注'
        ])
        # 写入数据
        for record in patient_log.records:
            writer.writerow([
                record.record_id,
                record.patient_id,
                record.card_number,
                record.institution_id,
                record.institution_name,
                record.access_type,
                record.data_scope,
                record.timestamp.strftime('%Y-%m-%d %H:%M:%S') if record.timestamp else '',
                record.related_encounter_id or '',
                record.remarks or ''
            ])


def export_patient_log_to_json(patient_log: HealthCardAccessLog, path: str) -> None:
    """导出患者访问记录为JSON格式

    Args:
        patient_log: 患者访问日志
        path: 输出文件路径
    """
    filepath = Path(path)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    data = {
        'patient_id': patient_log.patient_id,
        'total_access_count': patient_log.get_record_count(),
        'institution_count': patient_log.get_institution_count(),
        'first_access_time': patient_log.get_first_access_time().strftime('%Y-%m-%d %H:%M:%S') if patient_log.get_first_access_time() else None,
        'last_access_time': patient_log.get_last_access_time().strftime('%Y-%m-%d %H:%M:%S') if patient_log.get_last_access_time() else None,
        'data_scope_distribution': patient_log.get_data_scope_distribution(),
        'records': [
            {
                'record_id': r.record_id,
                'patient_id': r.patient_id,
                'card_number': r.card_number,
                'institution_id': r.institution_id,
                'institution_name': r.institution_name,
                'access_type': r.access_type,
                'data_scope': r.data_scope,
                'timestamp': r.timestamp.strftime('%Y-%m-%d %H:%M:%S') if r.timestamp else None,
                'related_encounter_id': r.related_encounter_id,
                'remarks': r.remarks
            }
            for r in patient_log.records
        ]
    }

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def export_anomaly_report_to_csv(results: list[RuleResult], path: str) -> None:
    """导出异常报告为CSV格式

    Args:
        results: 异常检测结果列表
        path: 输出文件路径
    """
    filepath = Path(path)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        # 写入表头
        writer.writerow([
            '规则名称', '患者ID', '机构ID', '机构名称',
            '严重程度', '描述', '时间戳', '详情'
        ])
        # 写入数据
        for result in results:
            details = json.dumps(result.details, ensure_ascii=False) if result.details else ''
            writer.writerow([
                result.rule_name,
                result.patient_id,
                result.institution_id,
                result.institution_name or '',
                result.severity,
                result.description,
                result.timestamp.strftime('%Y-%m-%d %H:%M:%S') if result.timestamp else '',
                details
            ])


def export_anomaly_report_to_json(results: list[RuleResult], path: str) -> None:
    """导出异常报告为JSON格式

    Args:
        results: 异常检测结果列表
        path: 输出文件路径
    """
    filepath = Path(path)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    from ..anomaly.rules import get_anomaly_summary

    data = {
        'total_count': len(results),
        'summary': get_anomaly_summary(results),
        'results': [
            {
                'rule_name': r.rule_name,
                'patient_id': r.patient_id,
                'institution_id': r.institution_id,
                'institution_name': r.institution_name,
                'severity': r.severity,
                'description': r.description,
                'timestamp': r.timestamp.strftime('%Y-%m-%d %H:%M:%S') if r.timestamp else None,
                'details': r.details
            }
            for r in results
        ]
    }

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def export_full_report(
    patient_logs: dict,
    institution_stats: dict,
    anomaly_results: list,
    output_dir: str
) -> dict:
    """导出完整报告（患者日志、机构统计、异常报告）

    Args:
        patient_logs: 患者日志字典
        institution_stats: 机构统计字典
        anomaly_results: 异常结果列表
        output_dir: 输出目录

    Returns:
        导出文件路径字典
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    exported_files = {}

    # 导出患者日志
    patient_csv_file = output_path / 'patient_logs.csv'
    patient_json_file = output_path / 'patient_logs.json'

    with open(patient_csv_file, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow([
            '患者ID', '记录数', '机构数', '首次访问', '末次访问'
        ])
        for pid, log in patient_logs.items():
            writer.writerow([
                pid,
                log.get_record_count(),
                log.get_institution_count(),
                log.get_first_access_time().strftime('%Y-%m-%d %H:%M:%S') if log.get_first_access_time() else '',
                log.get_last_access_time().strftime('%Y-%m-%d %H:%M:%S') if log.get_last_access_time() else ''
            ])
    exported_files['patient_logs_csv'] = str(patient_csv_file)

    with open(patient_json_file, 'w', encoding='utf-8') as f:
        json.dump(
            {pid: {
                'patient_id': pid,
                'total_access_count': log.get_record_count(),
                'institution_count': log.get_institution_count(),
                'first_access_time': log.get_first_access_time().strftime('%Y-%m-%d %H:%M:%S') if log.get_first_access_time() else None,
                'last_access_time': log.get_last_access_time().strftime('%Y-%m-%d %H:%M:%S') if log.get_last_access_time() else None,
                'data_scope_distribution': log.get_data_scope_distribution()
            } for pid, log in patient_logs.items()},
            f, ensure_ascii=False, indent=2
        )
    exported_files['patient_logs_json'] = str(patient_json_file)

    # 导出机构统计
    institution_csv_file = output_path / 'institution_stats.csv'
    institution_json_file = output_path / 'institution_stats.json'

    with open(institution_csv_file, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow([
            '机构ID', '机构名称', '访问次数', '患者人数', '首次访问', '末次访问', '访问类型'
        ])
        for iid, stats in institution_stats.items():
            writer.writerow([
                iid,
                stats.institution_name,
                stats.access_count,
                stats.patient_count,
                stats.first_access.strftime('%Y-%m-%d %H:%M:%S') if stats.first_access else '',
                stats.last_access.strftime('%Y-%m-%d %H:%M:%S') if stats.last_access else '',
                ','.join(stats.access_types) if stats.access_types else ''
            ])
    exported_files['institution_stats_csv'] = str(institution_csv_file)

    with open(institution_json_file, 'w', encoding='utf-8') as f:
        json.dump(
            {iid: {
                'institution_id': iid,
                'institution_name': stats.institution_name,
                'access_count': stats.access_count,
                'patient_count': stats.patient_count,
                'first_access': stats.first_access.strftime('%Y-%m-%d %H:%M:%S') if stats.first_access else None,
                'last_access': stats.last_access.strftime('%Y-%m-%d %H:%M:%S') if stats.last_access else None,
                'access_types': stats.access_types
            } for iid, stats in institution_stats.items()},
            f, ensure_ascii=False, indent=2
        )
    exported_files['institution_stats_json'] = str(institution_json_file)

    # 导出异常报告
    anomaly_csv_file = output_path / 'anomaly_report.csv'
    anomaly_json_file = output_path / 'anomaly_report.json'

    export_anomaly_report_to_csv(anomaly_results, str(anomaly_csv_file))
    exported_files['anomaly_report_csv'] = str(anomaly_csv_file)

    export_anomaly_report_to_json(anomaly_results, str(anomaly_json_file))
    exported_files['anomaly_report_json'] = str(anomaly_json_file)

    return exported_files


def export_institution_stats_to_csv(institution_stats: dict, path: str) -> None:
    """导出机构统计为CSV格式

    Args:
        institution_stats: 机构统计字典
        path: 输出文件路径
    """
    filepath = Path(path)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow([
            '机构ID', '机构名称', '访问次数', '患者人数', '首次访问', '末次访问', '访问类型'
        ])
        for iid, stats in institution_stats.items():
            writer.writerow([
                iid,
                stats.institution_name,
                stats.access_count,
                stats.patient_count,
                stats.first_access.strftime('%Y-%m-%d %H:%M:%S') if stats.first_access else '',
                stats.last_access.strftime('%Y-%m-%d %H:%M:%S') if stats.last_access else '',
                ','.join(stats.access_types) if stats.access_types else ''
            ])


def export_institution_stats_to_json(institution_stats: dict, path: str) -> None:
    """导出机构统计为JSON格式

    Args:
        institution_stats: 机构统计字典
        path: 输出文件路径
    """
    filepath = Path(path)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    data = {
        iid: {
            'institution_id': iid,
            'institution_name': stats.institution_name,
            'access_count': stats.access_count,
            'patient_count': stats.patient_count,
            'first_access': stats.first_access.strftime('%Y-%m-%d %H:%M:%S') if stats.first_access else None,
            'last_access': stats.last_access.strftime('%Y-%m-%d %H:%M:%S') if stats.last_access else None,
            'access_types': stats.access_types
        }
        for iid, stats in institution_stats.items()
    }

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)