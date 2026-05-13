"""HTML报告生成模块"""
import json
from pathlib import Path
from datetime import datetime
from typing import Optional

from ..models.access_log_models import HealthCardAccessLog
from ..aggregator.institution_aggregator import AccessStats
from ..anomaly.rules import RuleResult, get_anomaly_summary


def generate_html_report(
    patient_logs: dict,
    institution_stats: dict,
    anomaly_results: list,
    title: str = "健康档案读取透明化报告"
) -> str:
    """生成完整的HTML报告

    Args:
        patient_logs: 患者日志字典
        institution_stats: 机构统计字典
        anomaly_results: 异常结果列表
        title: 报告标题

    Returns:
        HTML字符串
    """
    # 计算统计数据
    total_records = sum(log.get_record_count() for log in patient_logs.values())
    total_patients = len(patient_logs)
    total_institutions = len(institution_stats)

    # 患者排名
    sorted_patients = sorted(
        [(pid, log) for pid, log in patient_logs.items()],
        key=lambda x: x[1].get_record_count(),
        reverse=True
    )[:10]

    # 机构排名
    sorted_institutions = sorted(
        institution_stats.items(),
        key=lambda x: x[1].access_count,
        reverse=True
    )[:10]

    # 异常摘要
    anomaly_summary = get_anomaly_summary(anomaly_results) if anomaly_results else {}

    # 生成时间轴数据
    timeline_data = []
    for pid, log in sorted_patients[:5]:
        for record in log.records[:10]:
            timeline_data.append({
                'timestamp': record.timestamp.strftime('%Y-%m-%d %H:%M'),
                'patient_id': pid,
                'institution_name': record.institution_name,
                'access_type': record.access_type,
                'data_scope': record.data_scope,
                'record_id': record.record_id
            })

    # 按时间排序
    timeline_data.sort(key=lambda x: x['timestamp'])

    # 构建JSON数据注入
    data_json = json.dumps({
        'patient_logs': {
            pid: {
                'patient_id': pid,
                'total_access_count': log.get_record_count(),
                'institution_count': log.get_institution_count(),
                'first_access_time': log.get_first_access_time().strftime('%Y-%m-%d %H:%M:%S') if log.get_first_access_time() else '',
                'last_access_time': log.get_last_access_time().strftime('%Y-%m-%d %H:%M:%S') if log.get_last_access_time() else '',
                'data_scope_distribution': log.get_data_scope_distribution()
            }
            for pid, log in patient_logs.items()
        },
        'institution_stats': {
            iid: {
                'institution_id': iid,
                'institution_name': stats.institution_name,
                'access_count': stats.access_count,
                'patient_count': stats.patient_count
            }
            for iid, stats in institution_stats.items()
        },
        'anomaly_results': [
            {
                'rule_name': r.rule_name,
                'patient_id': r.patient_id,
                'institution_name': r.institution_name,
                'severity': r.severity,
                'description': r.description,
                'timestamp': r.timestamp.strftime('%Y-%m-%d %H:%M:%S') if r.timestamp else ''
            }
            for r in anomaly_results
        ],
        'summary': {
            'total_records': total_records,
            'total_patients': total_patients,
            'total_institutions': total_institutions,
            'total_anomalies': len(anomaly_results)
        }
    }, ensure_ascii=False)

    # 生成表格行数据
    table_rows = []
    for pid, log in sorted_patients[:10]:
        table_rows.append(f"""
            <tr>
                <td>{pid}</td>
                <td>{log.get_record_count()}</td>
                <td>{log.get_institution_count()}</td>
                <td>{log.get_first_access_time().strftime('%Y-%m-%d') if log.get_first_access_time() else '-'}</td>
                <td>{log.get_last_access_time().strftime('%Y-%m-%d') if log.get_last_access_time() else '-'}</td>
            </tr>
        """)

    # 生成机构表格行
    institution_rows = []
    for iid, stats in sorted_institutions[:10]:
        institution_rows.append(f"""
            <tr>
                <td>{stats.institution_name[:20]}</td>
                <td>{stats.access_count}</td>
                <td>{stats.patient_count}</td>
            </tr>
        """)

    # 异常行
    anomaly_rows = []
    for r in anomaly_results[:50]:
        severity_class = 'badge-error' if r.severity == 'error' else ('badge-warning' if r.severity == 'warn' else 'badge-normal')
        anomaly_rows.append(f"""
            <tr class="anomaly-row">
                <td>{r.timestamp.strftime('%Y-%m-%d %H:%M') if r.timestamp else '-'}</td>
                <td>{r.rule_name}</td>
                <td>{r.patient_id}</td>
                <td>{r.institution_name[:15]}</td>
                <td><span class="timeline-badge {severity_class}">{r.severity}</span></td>
                <td>{r.description}</td>
            </tr>
        """)

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        :root {{
            --primary-blue: #1a3a5c;
            --secondary-blue: #2c5282;
            --light-blue: #e6f0f7;
            --accent-blue: #3182ce;
            --text-dark: #1a202c;
            --text-gray: #4a5568;
            --border-color: #cbd5e0;
            --success-green: #38a169;
            --warning-yellow: #d69e2e;
            --error-red: #e53e3e;
            --bg-white: #ffffff;
            --bg-gray: #f7fafc;
        }}
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background-color: var(--bg-gray);
            color: var(--text-dark);
            line-height: 1.6;
        }}
        .container {{ max-width: 1200px; margin: 0 auto; padding: 20px; }}
        .header {{
            background: linear-gradient(135deg, var(--primary-blue) 0%, var(--secondary-blue) 100%);
            color: white; padding: 30px 20px;
            border-radius: 8px; margin-bottom: 24px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}
        .header h1 {{ font-size: 28px; margin-bottom: 8px; }}
        .header p {{ opacity: 0.9; font-size: 14px; }}
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px; margin-bottom: 24px;
        }}
        .stat-card {{
            background: var(--bg-white);
            border-radius: 8px; padding: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.05);
            border-left: 4px solid var(--accent-blue);
        }}
        .stat-card.warning {{ border-left-color: var(--warning-yellow); }}
        .stat-card.error {{ border-left-color: var(--error-red); }}
        .stat-label {{ font-size: 12px; color: var(--text-gray); text-transform: uppercase; margin-bottom: 4px; }}
        .stat-value {{ font-size: 28px; font-weight: bold; }}
        .panel {{
            background: var(--bg-white);
            border-radius: 8px; margin-bottom: 24px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.05); overflow: hidden;
        }}
        .panel-header {{
            background-color: var(--light-blue);
            padding: 16px 20px;
            border-bottom: 1px solid var(--border-color);
        }}
        .panel-title {{ font-size: 16px; font-weight: 600; color: var(--primary-blue); }}
        .panel-body {{ padding: 20px; }}
        .data-table {{ width: 100%; border-collapse: collapse; }}
        .data-table th {{
            background-color: var(--light-blue);
            color: var(--primary-blue);
            font-weight: 600;
            text-align: left;
            padding: 12px 16px;
            font-size: 13px;
            border-bottom: 2px solid var(--border-color);
        }}
        .data-table td {{ padding: 12px 16px; border-bottom: 1px solid var(--border-color); font-size: 13px; }}
        .data-table tr:hover {{ background-color: var(--bg-gray); }}
        .anomaly-row {{ background-color: #fff5f5; }}
        .timeline-badge {{
            display: inline-block;
            padding: 2px 8px;
            font-size: 11px;
            border-radius: 10px;
        }}
        .badge-normal {{ background-color: var(--light-blue); color: var(--secondary-blue); }}
        .badge-warning {{ background-color: #fef3c7; color: #92400e; }}
        .badge-error {{ background-color: #fed7d7; color: #c53030; }}
        .tabs {{ display: flex; border-bottom: 2px solid var(--border-color); margin-bottom: 20px; }}
        .tab {{ padding: 12px 24px; font-size: 14px; color: var(--text-gray); cursor: pointer; border-bottom: 2px solid transparent; margin-bottom: -2px; }}
        .tab:hover {{ color: var(--accent-blue); }}
        .tab.active {{ color: var(--accent-blue); border-bottom-color: var(--accent-blue); font-weight: 600; }}
        .tab-content {{ display: none; }}
        .tab-content.active {{ display: block; }}
        .timeline {{ position: relative; padding-left: 30px; }}
        .timeline::before {{ content: ''; position: absolute; left: 10px; top: 0; bottom: 0; width: 2px; background-color: var(--border-color); }}
        .timeline-item {{ position: relative; margin-bottom: 20px; padding: 16px; background-color: var(--bg-gray); border-radius: 8px; border: 1px solid var(--border-color); }}
        .timeline-item::before {{ content: ''; position: absolute; left: -24px; top: 20px; width: 12px; height: 12px; border-radius: 50%; background-color: var(--accent-blue); border: 2px solid var(--bg-white); }}
        .timeline-item.anomaly {{ border-color: var(--error-red); background-color: #fff5f5; }}
        .timeline-item.anomaly::before {{ background-color: var(--error-red); }}
        .timeline-time {{ font-size: 12px; color: var(--text-gray); margin-bottom: 4px; }}
        .timeline-title {{ font-size: 14px; font-weight: 600; color: var(--text-dark); margin-bottom: 4px; }}
        .timeline-desc {{ font-size: 13px; color: var(--text-gray); }}
        .footer {{ text-align: center; padding: 20px; color: var(--text-gray); font-size: 12px; }}
        @media (max-width: 768px) {{
            .container {{ padding: 12px; }}
            .header h1 {{ font-size: 22px; }}
            .stats-grid {{ grid-template-columns: 1fr 1fr; }}
            .data-table {{ font-size: 12px; }}
            .data-table th, .data-table td {{ padding: 8px; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{title}</h1>
            <p>生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-label">总访问记录</div>
                <div class="stat-value">{total_records}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">涉及患者</div>
                <div class="stat-value">{total_patients}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">涉及机构</div>
                <div class="stat-value">{total_institutions}</div>
            </div>
            <div class="stat-card {'warning' if len(anomaly_results) > 0 else ''}">
                <div class="stat-label">异常记录</div>
                <div class="stat-value">{len(anomaly_results)}</div>
            </div>
        </div>

        <div class="panel">
            <div class="panel-header">
                <span class="panel-title">患者访问排名 (Top 10)</span>
            </div>
            <div class="panel-body">
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>患者ID</th>
                            <th>访问次数</th>
                            <th>涉及机构</th>
                            <th>首次访问</th>
                            <th>末次访问</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(table_rows)}
                    </tbody>
                </table>
            </div>
        </div>

        <div class="panel">
            <div class="panel-header">
                <span class="panel-title">机构访问排名 (Top 10)</span>
            </div>
            <div class="panel-body">
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>机构名称</th>
                            <th>访问次数</th>
                            <th>患者人数</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(institution_rows)}
                    </tbody>
                </table>
            </div>
        </div>

        <div class="panel">
            <div class="panel-header">
                <span class="panel-title">异常检测报告</span>
            </div>
            <div class="tab-content active" id="anomalyTab">
                <div class="panel-body">
                    <table class="data-table">
                        <thead>
                            <tr>
                                <th>时间</th>
                                <th>规则</th>
                                <th>患者</th>
                                <th>机构</th>
                                <th>严重程度</th>
                                <th>描述</th>
                            </tr>
                        </thead>
                        <tbody>
                            {''.join(anomaly_rows) if anomaly_rows else '<tr><td colspan="6" style="text-align:center;">未检测到异常</td></tr>'}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>

        <div class="footer">
            <p>健康档案读取透明化工具 - 报告生成</p>
        </div>
    </div>

    <!-- 内嵌数据用于JavaScript交互 -->
    <script type="application/json" id="report-data">{data_json}</script>
    <script>
        // 从嵌入的JSON数据初始化
        document.addEventListener('DOMContentLoaded', function() {{
            const dataEl = document.getElementById('report-data');
            if (dataEl) {{
                try {{
                    window.reportData = JSON.parse(dataEl.textContent);
                }} catch (e) {{
                    console.error('Failed to parse report data:', e);
                }}
            }}
        }});
    </script>
</body>
</html>"""
    return html


def export_to_html(
    patient_logs: dict,
    institution_stats: dict,
    anomaly_results: list,
    output_path: str = None
) -> str:
    """导出HTML报告到文件

    Args:
        patient_logs: 患者日志字典
        institution_stats: 机构统计字典
        anomaly_results: 异常结果列表
        output_path: 输出文件路径，如果为None则使用默认命名

    Returns:
        实际输出的文件路径
    """
    if output_path is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"health_record_access_{timestamp}.html"

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    html_content = generate_html_report(patient_logs, institution_stats, anomaly_results)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)

    return str(output_path)