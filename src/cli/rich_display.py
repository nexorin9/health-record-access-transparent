"""CLI表格展示模块 - 使用rich库实现美观的表格展示"""
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.box import Box, SIMPLE, HEAVY
from typing import List

from ..models.access_log_models import HealthCardAccessLog, AccessRecord
from ..aggregator.institution_aggregator import AccessStats
from ..anomaly.rules import RuleResult


# 蓝色主题色
BLUE = "cyan"
DARK_BLUE = "blue"
WHITE = "white"
YELLOW = "yellow"
RED = "red"
GREEN = "green"
MAGENTA = "magenta"


console = Console()


def print_banner() -> None:
    """打印工具标题"""
    banner_text = Text()
    banner_text.append("╔══════════════════════════════════════════════════════════════╗\n", style="bold cyan")
    banner_text.append("║           健康档案读取透明化工具 v1.0                        ║\n", style="bold cyan")
    banner_text.append("║           Health Record Access Transparency Tool              ║\n", style="cyan")
    banner_text.append("╚══════════════════════════════════════════════════════════════╝", style="bold cyan")

    console.print(banner_text)
    console.print()


class PatientAccessTable:
    """患者访问记录表格"""

    @staticmethod
    def render(patient_log: HealthCardAccessLog, top_n: int = 50) -> None:
        """
        渲染患者访问记录表格

        Args:
            patient_log: 患者访问日志聚合
            top_n: 显示前N条记录
        """
        table = Table(
            title=f"[bold cyan]患者 {patient_log.patient_id} 访问记录[/bold cyan]",
            box=SIMPLE,
            header_style="bold cyan",
            border_style="cyan",
            show_lines=True,
            width=console.width if console.width else 120
        )

        table.add_column("时间", style="white", min_width=16)
        table.add_column("机构名称", style="cyan", min_width=20)
        table.add_column("访问类型", style="yellow", min_width=10)
        table.add_column("数据范围", style="magenta", min_width=15)
        table.add_column("就诊ID", style="dim", min_width=12)
        table.add_column("备注", style="dim", min_width=15)

        records = patient_log.records[:top_n]
        for record in records:
            table.add_row(
                record.timestamp.strftime("%Y-%m-%d %H:%M"),
                record.institution_name,
                record.access_type,
                record.data_scope,
                record.related_encounter_id or "-",
                record.remarks or "-"
            )

        console.print(table)

        if len(patient_log.records) > top_n:
            console.print(f"[dim]... 共 {len(patient_log.records)} 条记录，显示前 {top_n} 条[/dim]")


class InstitutionStatsTable:
    """机构统计数据表格"""

    @staticmethod
    def render(stats_list: List[AccessStats], title: str = None) -> None:
        """
        渲染机构统计表格

        Args:
            stats_list: 机构统计列表
            title: 表格标题
        """
        table_title = title or "[bold cyan]机构访问统计[/bold cyan]"

        table = Table(
            title=table_title,
            box=SIMPLE,
            header_style="bold cyan",
            border_style="cyan",
            show_lines=False
        )

        table.add_column("排名", style="cyan", justify="center", min_width=4)
        table.add_column("机构名称", style="cyan", min_width=18)
        table.add_column("访问次数", style="yellow", justify="right", min_width=8)
        table.add_column("患者人数", style="magenta", justify="right", min_width=8)
        table.add_column("首次访问", style="white", min_width=14)
        table.add_column("末次访问", style="white", min_width=14)

        for i, stats in enumerate(stats_list, 1):
            first_str = stats.first_access.strftime("%m-%d %H:%M") if stats.first_access else "-"
            last_str = stats.last_access.strftime("%m-%d %H:%M") if stats.last_access else "-"

            # 根据访问次数设置颜色
            count_style = "yellow"
            if stats.access_count > 50:
                count_style = "red bold"
            elif stats.access_count > 20:
                count_style = "yellow bold"

            table.add_row(
                str(i),
                stats.institution_name[:18],  # 截断过长的名称
                f"[{count_style}]{stats.access_count}[/{count_style}]",
                str(stats.patient_count),
                first_str,
                last_str
            )

        console.print(table)


class AnomalyTable:
    """异常记录表格"""

    @staticmethod
    def render(results: List[RuleResult], top_n: int = 50) -> None:
        """
        渲染异常记录表格

        Args:
            results: 异常检测结果列表
            top_n: 显示前N条
        """
        if not results:
            console.print(Panel("[green]未检测到异常[/green]", box=SIMPLE))
            return

        table = Table(
            title=f"[bold red]异常检测报告 (共 {len(results)} 条)[/bold red]",
            box=SIMPLE,
            header_style="bold red",
            border_style="red",
            show_lines=True,
            width=console.width if console.width else 120
        )

        table.add_column("序号", style="red", justify="center", min_width=4)
        table.add_column("时间", style="white", min_width=16)
        table.add_column("严重程度", style="red", min_width=8)
        table.add_column("规则名称", style="yellow", min_width=15)
        table.add_column("患者ID", style="magenta", min_width=10)
        table.add_column("机构名称", style="cyan", min_width=15)
        table.add_column("描述", style="white", min_width=25)

        for i, result in enumerate(results[:top_n], 1):
            # 严重程度颜色
            severity_style = "green"
            if result.severity == "error":
                severity_style = "red bold"
            elif result.severity == "warn":
                severity_style = "yellow"

            table.add_row(
                str(i),
                result.timestamp.strftime("%Y-%m-%d %H:%M"),
                f"[{severity_style}]{result.severity}[/{severity_style}]",
                result.rule_name,
                result.patient_id,
                result.institution_name,
                result.description[:50] + "..." if len(result.description) > 50 else result.description
            )

        console.print(table)

        if len(results) > top_n:
            console.print(f"[dim]... 共 {len(results)} 条异常，显示前 {top_n} 条[/dim]")


class SummaryPanel:
    """摘要面板"""

    @staticmethod
    def render(summary: dict, title: str = "统计摘要") -> None:
        """
        渲染统计摘要面板

        Args:
            summary: 摘要数据字典
            title: 面板标题
        """
        content = []

        for key, value in summary.items():
            if isinstance(value, dict):
                content.append(f"[cyan]{key}:[/cyan]")
                for k, v in value.items():
                    content.append(f"  {k}: [yellow]{v}[/yellow]")
            elif isinstance(value, list):
                content.append(f"[cyan]{key}:[/cyan]")
                for item in value[:10]:  # 只显示前10条
                    content.append(f"  - {item}")
                if len(value) > 10:
                    content.append(f"  ... 共 {len(value)} 条")
            else:
                content.append(f"[cyan]{key}:[/cyan] [yellow]{value}[/yellow]")

        if content:
            panel = Panel(
                "\n".join(content),
                title=f"[bold cyan]{title}[/bold cyan]",
                box=SIMPLE,
                border_style="cyan"
            )
            console.print(panel)


def print_patient_summary(patient_log: HealthCardAccessLog) -> None:
    """打印患者摘要信息"""
    console.print()
    console.print(f"[bold cyan]患者ID:[/bold cyan] {patient_log.patient_id}")
    console.print(f"[bold cyan]总访问次数:[/bold cyan] [yellow]{patient_log.get_record_count()}[/yellow]")
    console.print(f"[bold cyan]涉及机构数:[/bold cyan] [yellow]{patient_log.get_institution_count()}[/yellow]")

    first_time = patient_log.get_first_access_time()
    last_time = patient_log.get_last_access_time()
    if first_time:
        console.print(f"[bold cyan]首次访问:[/bold cyan] {first_time.strftime('%Y-%m-%d %H:%M:%S')}")
    if last_time:
        console.print(f"[bold cyan]末次访问:[/bold cyan] {last_time.strftime('%Y-%m-%d %H:%M:%S')}")

    scope_dist = patient_log.get_data_scope_distribution()
    if scope_dist:
        console.print()
        console.print("[bold cyan]数据类型分布:[/bold cyan]")
        for scope, count in sorted(scope_dist.items(), key=lambda x: x[1], reverse=True):
            console.print(f"  [magenta]{scope}:[/magenta] [yellow]{count}[/yellow]")


def print_institution_summary(stats: AccessStats) -> None:
    """打印机构摘要信息"""
    console.print()
    console.print(f"[bold cyan]机构ID:[/bold cyan] {stats.institution_id}")
    console.print(f"[bold cyan]机构名称:[/bold cyan] [cyan]{stats.institution_name}[/cyan]")
    console.print(f"[bold cyan]访问次数:[/bold cyan] [yellow]{stats.access_count}[/yellow]")
    console.print(f"[bold cyan]患者人数:[/bold cyan] [yellow]{stats.patient_count}[/yellow]")

    first_str = stats.first_access.strftime("%Y-%m-%d %H:%M") if stats.first_access else "-"
    last_str = stats.last_access.strftime("%Y-%m-%d %H:%M") if stats.last_access else "-"
    console.print(f"[bold cyan]首次访问:[/bold cyan] {first_str}")
    console.print(f"[bold cyan]末次访问:[/bold cyan] {last_str}")

    if stats.access_types:
        console.print(f"[bold cyan]访问类型:[/bold cyan] {', '.join(sorted(stats.access_types))}")


def print_time_range(patient_log: HealthCardAccessLog) -> None:
    """打印患者时间范围信息"""
    first_time = patient_log.get_first_access_time()
    last_time = patient_log.get_last_access_time()

    console.print()
    console.print("[bold cyan]时间范围:[/bold cyan]")
    if first_time:
        console.print(f"  [cyan]首次访问:[/cyan] [yellow]{first_time.strftime('%Y-%m-%d %H:%M:%S')}[/yellow]")
    if last_time:
        console.print(f"  [cyan]末次访问:[/cyan] [yellow]{last_time.strftime('%Y-%m-%d %H:%M:%S')}[/yellow]")
    if first_time and last_time:
        delta = last_time - first_time
        days = delta.days
        hours, remainder = divmod(delta.seconds, 3600)
        minutes = remainder // 60
        console.print(f"  [cyan]时间跨度:[/cyan] [yellow]{days}天 {hours}小时 {minutes}分钟[/yellow]")


def print_patient_ranking(patient_logs: dict, top_n: int = 10) -> None:
    """打印患者访问次数排名"""
    console.print()
    console.print(f"[bold cyan]患者访问次数排名 (Top {top_n}):[/bold cyan]")

    # 按访问次数排序
    sorted_patients = sorted(
        [(pid, log) for pid, log in patient_logs.items()],
        key=lambda x: x[1].get_record_count(),
        reverse=True
    )[:top_n]

    table = Table(
        box=SIMPLE,
        header_style="bold cyan",
        border_style="cyan",
        show_lines=False
    )
    table.add_column("排名", style="cyan", justify="center", min_width=4)
    table.add_column("患者ID", style="magenta", min_width=10)
    table.add_column("访问次数", style="yellow", justify="right", min_width=8)
    table.add_column("涉及机构数", style="green", justify="right", min_width=8)

    for i, (pid, log) in enumerate(sorted_patients, 1):
        count_style = "yellow"
        if log.get_record_count() > 50:
            count_style = "red bold"
        elif log.get_record_count() > 20:
            count_style = "yellow bold"

        table.add_row(
            str(i),
            pid,
            f"[{count_style}]{log.get_record_count()}[/{count_style}]",
            str(log.get_institution_count())
        )

    console.print(table)


def print_institution_ranking(institution_stats: dict, top_n: int = 10) -> None:
    """打印机构访问次数排名"""
    console.print()
    console.print(f"[bold cyan]机构访问次数排名 (Top {top_n}):[/bold cyan]")

    # 按访问次数排序
    sorted_institutions = sorted(
        institution_stats.items(),
        key=lambda x: x[1].access_count,
        reverse=True
    )[:top_n]

    table = Table(
        box=SIMPLE,
        header_style="bold cyan",
        border_style="cyan",
        show_lines=False
    )
    table.add_column("排名", style="cyan", justify="center", min_width=4)
    table.add_column("机构名称", style="cyan", min_width=20)
    table.add_column("访问次数", style="yellow", justify="right", min_width=8)
    table.add_column("患者人数", style="magenta", justify="right", min_width=8)

    for i, (iid, stats) in enumerate(sorted_institutions, 1):
        count_style = "yellow"
        if stats.access_count > 50:
            count_style = "red bold"
        elif stats.access_count > 20:
            count_style = "yellow bold"

        table.add_row(
            str(i),
            stats.institution_name[:18],
            f"[{count_style}]{stats.access_count}[/{count_style}]",
            str(stats.patient_count)
        )

    console.print(table)


def print_anomaly_summary(anomaly_results: list) -> None:
    """打印异常检测摘要"""
    console.print()
    console.print("[bold red]异常检测摘要:[/bold red]")

    if not anomaly_results:
        console.print("[green]未检测到异常[/green]")
        return

    # 统计各类异常数量
    from ..anomaly.rules import get_anomaly_summary
    summary = get_anomaly_summary(anomaly_results)

    table = Table(
        box=SIMPLE,
        header_style="bold red",
        border_style="red",
        show_lines=False
    )
    table.add_column("统计维度", style="cyan", min_width=15)
    table.add_column("分类", style="white", min_width=25)
    table.add_column("数量", style="yellow", justify="right", min_width=8)

    # 按严重程度
    by_severity = summary.get("by_severity", {})
    for severity, count in sorted(by_severity.items(), key=lambda x: x[1], reverse=True):
        severity_label = f"[red]{severity}[/red]" if severity == "error" else f"[yellow]{severity}[/yellow]"
        table.add_row("严重程度", severity_label, str(count))

    # 按规则类型
    by_rule = summary.get("by_rule", {})
    for rule, count in sorted(by_rule.items(), key=lambda x: x[1], reverse=True):
        table.add_row("规则类型", rule, str(count))

    console.print(table)

    # 显示Top异常
    console.print()
    console.print(f"[bold red]异常记录总数:[/bold red] [yellow]{len(anomaly_results)}[/yellow]")