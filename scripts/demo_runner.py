"""演示脚本 - 自动运行多个查询场景
通过调用主 CLI 模块执行演示
"""
import subprocess
import sys
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent


def run_demo_case_1():
    """演示场景1: 查询示例患者，输出摘要"""
    print("=" * 60)
    print("演示场景1: 查询示例患者访问记录")
    print("=" * 60)

    # 调用 CLI 查询患者 P001
    result = subprocess.run(
        [sys.executable, "-m", "src", "--patient-id", "P001"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace'
    )

    if result.returncode == 0:
        print(result.stdout)
    else:
        print(f"执行出错: {result.stderr}")

    print("演示场景1完成\n")


def run_demo_case_2():
    """演示场景2: 输出异常检测报告"""
    print("=" * 60)
    print("演示场景2: 异常检测报告")
    print("=" * 60)

    # 调用 CLI 执行异常检测
    result = subprocess.run(
        [sys.executable, "-m", "src", "--anomaly"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace'
    )

    if result.returncode == 0:
        print(result.stdout)
    else:
        print(f"执行出错: {result.stderr}")

    print("演示场景2完成\n")


def run_demo_case_3():
    """演示场景3: 生成HTML报告"""
    print("=" * 60)
    print("演示场景3: 生成HTML报告")
    print("=" * 60)

    output_file = PROJECT_ROOT / "health_record_access_demo_report.html"

    # 调用 CLI 导出 HTML
    result = subprocess.run(
        [sys.executable, "-m", "src", "--export-html", str(output_file)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace'
    )

    if result.returncode == 0:
        print(result.stdout)
        if output_file.exists():
            size = output_file.stat().st_size / 1024
            print(f"\nHTML报告已生成: {output_file}")
            print(f"文件大小: {size:.1f} KB")
    else:
        print(f"执行出错: {result.stderr}")

    print("演示场景3完成\n")


def main():
    """主函数 - 自动执行所有演示场景"""
    print("\n" + "=" * 60)
    print("健康档案读取透明化工具 - 演示模式")
    print("=" * 60 + "\n")

    try:
        run_demo_case_1()
        run_demo_case_2()
        run_demo_case_3()

        print("=" * 60)
        print("所有演示场景执行完成！")
        print("=" * 60)
        print("\n您可以:")
        print("  - 查看生成的 HTML 报告")
        print("  - 运行 'python -m src --summary' 查看整体统计")
        print("  - 运行 'python -m src --patient-id P001' 查询特定患者")
        print("  - 运行 'python -m src --anomaly' 查看异常报告")

    except Exception as e:
        print(f"\n演示执行出错: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()