"""CLI工具主入口 - 健康档案读取透明化工具"""
import argparse
import json
import sys
from pathlib import Path
from datetime import datetime

# 导入项目模块
from ..loaders.csv_loader import DataLoaderFacade
from ..aggregator.patient_aggregator import PatientAggregator
from ..aggregator.institution_aggregator import InstitutionAggregator
from ..anomaly.rule_engine import AnomalyRuleEngine

# 导入rich显示模块
from .rich_display import (
    print_banner,
    PatientAccessTable,
    InstitutionStatsTable,
    AnomalyTable,
    SummaryPanel,
    print_patient_summary,
    print_institution_summary,
    print_patient_ranking,
    print_institution_ranking,
    print_anomaly_summary,
    print_time_range,
    console
)

# 导入导出模块
from .export import (
    export_patient_log_to_csv,
    export_patient_log_to_json,
    export_anomaly_report_to_csv,
    export_full_report,
    export_institution_stats_to_csv,
    export_institution_stats_to_json,
)

# 导入HTML导出模块
from .html_exporter import export_to_html


def print_banner():
    """打印工具标题"""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║           健康档案读取透明化工具 v1.0                          ║
║           Health Record Access Transparency Tool              ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        prog="health-record-access",
        description="健康档案读取透明化工具 - 查询患者健康卡被查记录、机构统计和异常检测",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python -m health_record_access --summary
  python -m health_record_access --patient-id P001
  python -m health_record_access --institution-id I001
  python -m health_record_access --anomaly
  python -m health_record_access --patient-id P001 --output-format json
  python -m health_record_access --load-data ./data --summary
        """
    )

    parser.add_argument(
        "--load-data",
        type=str,
        default=None,
        help="数据目录路径（默认: src/data/）"
    )

    parser.add_argument(
        "--patient-id",
        type=str,
        default=None,
        help="查询指定患者ID的健康卡访问记录"
    )

    parser.add_argument(
        "--institution-id",
        type=str,
        default=None,
        help="查询指定机构的访问统计"
    )

    parser.add_argument(
        "--anomaly",
        action="store_true",
        help="执行异常检测并显示异常报告"
    )

    parser.add_argument(
        "--summary",
        action="store_true",
        help="显示整体统计摘要"
    )

    parser.add_argument(
        "--output-format",
        type=str,
        choices=["table", "json", "html"],
        default="table",
        help="输出格式 (默认: table)"
    )

    parser.add_argument(
        "--top-n",
        type=int,
        default=10,
        help="排名显示前N条 (默认: 10)"
    )

    parser.add_argument(
        "--export",
        type=str,
        default=None,
        help="导出报告到指定目录（CSV/JSON格式）"
    )

    parser.add_argument(
        "--export-html",
        type=str,
        default=None,
        help="导出HTML报告到指定文件路径"
    )

    return parser


def load_data(data_dir: str = None) -> tuple:
    """
    加载数据

    Args:
        data_dir: 数据目录路径

    Returns:
        (records, institutions, patient_logs, institution_stats)
    """
    if data_dir is None:
        # 默认路径
        data_dir = Path(__file__).parent.parent / "data"
    else:
        data_dir = Path(data_dir)

    # 确保路径存在
    if not data_dir.exists():
        print(f"错误: 数据目录不存在: {data_dir}")
        sys.exit(1)

    records_path = data_dir / "access_records.csv"
    institutions_path = data_dir / "institutions.csv"

    if not records_path.exists():
        print(f"错误: 访问记录文件不存在: {records_path}")
        sys.exit(1)

    # 加载数据
    loader = DataLoaderFacade()
    records = loader.load_access_records(str(records_path))

    institutions = []
    institution_map = {}
    if institutions_path.exists():
        institutions = loader.load_institutions(str(institutions_path))
        institution_map = {inst.institution_id: inst for inst in institutions}

    # 聚合
    patient_logs = PatientAggregator.aggregate_by_patient(records)
    institution_stats = InstitutionAggregator.aggregate_by_institution(records, institution_map)
    InstitutionAggregator.calculate_patient_counts(institution_stats, records)

    return records, institutions, patient_logs, institution_stats, institution_map


def print_global_summary(
    patient_logs: dict,
    institution_stats: dict,
    anomaly_results: list = None
):
    """打印整体统计摘要（使用rich格式）"""
    console.print()

    total_records = sum(log.get_record_count() for log in patient_logs.values())
    total_patients = len(patient_logs)
    total_institutions = len(institution_stats)

    summary_data = {
        "总访问记录数": str(total_records),
        "涉及患者数": str(total_patients),
        "涉及机构数": str(total_institutions),
    }

    if anomaly_results:
        summary_data["异常总数"] = str(len(anomaly_results))

    SummaryPanel.render(summary_data, title="整体统计摘要")

    # 显示患者排名
    print_patient_ranking(patient_logs, top_n=10)

    # 显示机构排名
    print_institution_ranking(institution_stats, top_n=10)

    # 显示异常摘要
    if anomaly_results:
        print_anomaly_summary(anomaly_results)


def print_patient_detail(patient_id: str, patient_logs: dict, institution_map: dict, top_n: int = 100):
    """打印患者详细访问记录（使用rich格式）"""
    if patient_id not in patient_logs:
        console.print(f"[bold red]错误:[/bold red] 未找到患者 {patient_id} 的记录")
        return

    log = patient_logs[patient_id]

    # 打印患者摘要
    print_patient_summary(log)

    # 打印时间范围
    print_time_range(log)

    # 打印访问记录表格
    console.print()
    console.print("[bold cyan]访问记录明细:[/bold cyan]")
    PatientAccessTable.render(log, top_n=top_n)


def print_institution_detail(institution_id: str, institution_stats: dict):
    """打印机构详细统计（使用rich格式）"""
    if institution_id not in institution_stats:
        console.print(f"[bold red]错误:[/bold red] 未找到机构 {institution_id} 的记录")
        return

    stats = institution_stats[institution_id]

    # 打印机构摘要
    print_institution_summary(stats)


def print_anomaly_report(anomaly_results: list):
    """打印异常报告（使用rich格式）"""
    console.print()
    if not anomaly_results:
        console.print(Panel("[green]未检测到异常![/green]", title="异常检测报告", box=SIMPLE))
        return

    from ..anomaly.rules import get_anomaly_summary

    summary = get_anomaly_summary(anomaly_results)

    # 显示异常统计摘要
    summary_data = {
        "异常总数": str(len(anomaly_results)),
        "按严重程度": [f"{k}: {v}" for k, v in summary.get("by_severity", {}).items()],
        "按规则类型": [f"{k}: {v}" for k, v in summary.get("by_rule", {}).items()],
    }
    SummaryPanel.render(summary_data, title="异常检测统计摘要")

    # 显示异常详细表格
    console.print()
    console.print("[bold red]异常详细记录:[/bold red]")
    AnomalyTable.render(anomaly_results, top_n=50)


def export_to_json(
    patient_logs: dict,
    institution_stats: dict,
    anomaly_results: list,
    patient_id: str = None,
    institution_id: str = None
) -> dict:
    """导出为JSON格式"""
    from ..anomaly.rules import get_anomaly_summary

    result = {
        "export_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "query": {}
    }

    if patient_id:
        result["query"]["patient_id"] = patient_id
        if patient_id in patient_logs:
            log = patient_logs[patient_id]
            result["patient"] = {
                "patient_id": patient_id,
                "total_access_count": log.get_record_count(),
                "institution_count": log.get_institution_count(),
                "first_access_time": log.get_first_access_time().strftime("%Y-%m-%d %H:%M:%S") if log.get_first_access_time() else None,
                "last_access_time": log.get_last_access_time().strftime("%Y-%m-%d %H:%M:%S") if log.get_last_access_time() else None,
                "data_scope_distribution": log.get_data_scope_distribution(),
                "records": [
                    {
                        "record_id": r.record_id,
                        "institution_id": r.institution_id,
                        "institution_name": r.institution_name,
                        "access_type": r.access_type,
                        "data_scope": r.data_scope,
                        "timestamp": r.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                        "remarks": r.remarks
                    }
                    for r in log.records
                ]
            }

    if institution_id:
        result["query"]["institution_id"] = institution_id
        if institution_id in institution_stats:
            stats = institution_stats[institution_id]
            result["institution"] = {
                "institution_id": institution_id,
                "institution_name": stats.institution_name,
                "access_count": stats.access_count,
                "patient_count": stats.patient_count,
                "first_access": stats.first_access.strftime("%Y-%m-%d %H:%M") if stats.first_access else None,
                "last_access": stats.last_access.strftime("%Y-%m-%d %H:%M") if stats.last_access else None,
                "access_types": stats.access_types
            }

    if anomaly_results:
        result["anomaly"] = {
            "total_count": len(anomaly_results),
            "summary": get_anomaly_summary(anomaly_results),
            "results": [
                {
                    "rule_name": r.rule_name,
                    "patient_id": r.patient_id,
                    "institution_id": r.institution_id,
                    "severity": r.severity,
                    "description": r.description,
                    "timestamp": r.timestamp.strftime("%Y-%m-%d %H:%M:%S")
                }
                for r in anomaly_results
            ]
        }

    # 全局摘要
    if not patient_id and not institution_id:
        result["summary"] = {
            "total_records": sum(log.get_record_count() for log in patient_logs.values()),
            "total_patients": len(patient_logs),
            "total_institutions": len(institution_stats),
            "top_patients": [
                {"patient_id": pid, "access_count": log.get_record_count()}
                for pid, log in PatientAggregator.sort_patients_by_access_count(patient_logs)[:10]
            ]
        }

    return result


def main():
    """CLI主入口函数"""
    parser = create_parser()
    args = parser.parse_args()

    # 如果没有任何参数，显示帮助
    if len(sys.argv) == 1:
        parser.print_help()
        return

    # 打印横幅
    if args.output_format == "table":
        print_banner()

    # 加载数据
    try:
        records, institutions, patient_logs, institution_stats, institution_map = load_data(args.load_data)
    except Exception as e:
        print(f"错误: 数据加载失败: {e}")
        sys.exit(1)

    # 执行异常检测
    anomaly_engine = AnomalyRuleEngine()
    anomaly_results = anomaly_engine.run_all_rules(records)

    # 根据参数执行不同操作
    if args.summary:
        if args.output_format == "json":
            data = export_to_json(patient_logs, institution_stats, anomaly_results)
            print(json.dumps(data, ensure_ascii=False, indent=2))
        elif args.output_format == "html":
            print("HTML格式输出需要在完整实现后使用 --export-html 参数")
        else:
            print_global_summary(patient_logs, institution_stats, anomaly_results)

    if args.patient_id:
        if args.output_format == "json":
            data = export_to_json(patient_logs, institution_stats, anomaly_results, patient_id=args.patient_id)
            print(json.dumps(data, ensure_ascii=False, indent=2))
        elif args.output_format == "html":
            print("HTML格式输出需要在完整实现后使用 --export-html 参数")
        else:
            print_patient_detail(args.patient_id, patient_logs, institution_map)

    if args.institution_id:
        if args.output_format == "json":
            data = export_to_json(patient_logs, institution_stats, anomaly_results, institution_id=args.institution_id)
            print(json.dumps(data, ensure_ascii=False, indent=2))
        elif args.output_format == "html":
            print("HTML格式输出需要在完整实现后使用 --export-html 参数")
        else:
            print_institution_detail(args.institution_id, institution_stats)

    if args.anomaly:
        if args.output_format == "json":
            data = export_to_json(patient_logs, institution_stats, anomaly_results)
            print(json.dumps(data, ensure_ascii=False, indent=2))
        elif args.output_format == "html":
            print("HTML格式输出需要在完整实现后使用 --export-html 参数")
        else:
            print_anomaly_report(anomaly_results)

    # 处理导出请求
    if args.export:
        output_dir = args.export
        console.print(f"[bold cyan]正在导出报告到:[/bold cyan] {output_dir}")

        if args.patient_id and args.patient_id in patient_logs:
            # 导出指定患者的日志
            patient_log = patient_logs[args.patient_id]
            csv_path = Path(output_dir) / f"patient_{args.patient_id}_log.csv"
            json_path = Path(output_dir) / f"patient_{args.patient_id}_log.json"
            export_patient_log_to_csv(patient_log, str(csv_path))
            export_patient_log_to_json(patient_log, str(json_path))
            console.print(f"[green]已导出患者 {args.patient_id} 日志到:[/green]")
            console.print(f"  - {csv_path}")
            console.print(f"  - {json_path}")
        elif args.institution_id and args.institution_id in institution_stats:
            # 导出指定机构的统计
            csv_path = Path(output_dir) / f"institution_{args.institution_id}_stats.csv"
            json_path = Path(output_dir) / f"institution_{args.institution_id}_stats.json"
            export_institution_stats_to_csv({args.institution_id: institution_stats[args.institution_id]}, str(csv_path))
            export_institution_stats_to_json({args.institution_id: institution_stats[args.institution_id]}, str(json_path))
            console.print(f"[green]已导出机构 {args.institution_id} 统计到:[/green]")
            console.print(f"  - {csv_path}")
            console.print(f"  - {json_path}")
        else:
            # 导出完整报告
            exported = export_full_report(patient_logs, institution_stats, anomaly_results, output_dir)
            console.print(f"[green]已导出完整报告:[/green]")
            for name, path in exported.items():
                console.print(f"  - {path}")

    # 处理HTML导出请求
    if args.export_html:
        output_path = args.export_html
        console.print(f"[bold cyan]正在导出HTML报告到:[/bold cyan] {output_path}")
        actual_path = export_to_html(patient_logs, institution_stats, anomaly_results, output_path)
        console.print(f"[green]已成功导出HTML报告:[/green]")
        console.print(f"  - {actual_path}")


if __name__ == "__main__":
    main()