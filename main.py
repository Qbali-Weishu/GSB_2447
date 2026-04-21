#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
库存周期预警工具
- 读取各SKU的库存数据和销售预测数据
- 计算库存周转天数并与安全库存天数对比
- 生成气泡图，标注高风险SKU
- 自动生成测试数据覆盖各种场景
- 支持多种输出格式：table, csv, markdown
"""

import argparse
import os
from typing import List, Dict, Any

from core import InventoryAnalyzer, SKUAnalysis, AlertType, AnalysisConfig
from data_generator import SKUDataGenerator
from visualizer import InventoryVisualizer
from table_formatter import create_table, create_markdown_table, create_csv


def generate_report_data(analysis_list: List[SKUAnalysis]) -> Dict[str, Any]:
    analyzer = InventoryAnalyzer()
    summary = analyzer.get_summary_statistics(analysis_list)

    total_valid_for_avg = summary.total_sku - summary.infinite_turnover_count - summary.negative_turnover_count

    sluggish_items = [a for a in analysis_list if a.alert_type == AlertType.SLUGGISH]
    stockout_items = [a for a in analysis_list if a.alert_type == AlertType.STOCKOUT_RISK]
    anomaly_items = [a for a in analysis_list if a.alert_type == AlertType.DATA_ANOMALY]

    return {
        'summary': summary,
        'total_valid_for_avg': total_valid_for_avg,
        'sluggish_items': sorted(sluggish_items, key=lambda x: x.risk_score, reverse=True),
        'stockout_items': sorted(stockout_items, key=lambda x: x.risk_score, reverse=True),
        'anomaly_items': anomaly_items
    }


def format_turnover_days(turnover_days: float) -> str:
    if turnover_days == float('inf'):
        return "∞"
    elif turnover_days == float('-inf'):
        return "-∞"
    else:
        return f"{turnover_days:.1f}"


def generate_table_report(report_data: Dict[str, Any]) -> str:
    summary = report_data['summary']
    total_valid_for_avg = report_data['total_valid_for_avg']

    lines = []
    lines.append("=" * 70)
    lines.append("库存预警分析报告")
    lines.append("=" * 70)

    basic_stats_headers = ["统计项", "数值"]
    basic_stats_rows = [
        ["总SKU数量", f"{summary.total_sku} 个"],
        ["总库存量", f"{summary.total_inventory:,.0f} 件"],
        ["总库存金额", f"{summary.total_inventory_amount:,.2f} 元"],
        ["总日均销量", f"{summary.total_daily_sales:,.1f} 件/天"],
    ]
    lines.append("\n【基本统计】")
    lines.append(create_table(basic_stats_headers, basic_stats_rows))

    lines.append("\n【平均周转天数】")
    avg_table_headers = ["统计项", "数值"]
    avg_table_rows = [
        ["平均周转天数", f"{summary.avg_turnover_days:.1f} 天"],
        ["有效计算SKU数量", f"{total_valid_for_avg} 个"],
    ]
    lines.append(create_table(avg_table_headers, avg_table_rows))

    if summary.infinite_turnover_count > 0 or summary.negative_turnover_count > 0:
        lines.append("")
        lines.append("⚠ 以下SKU在计算平均值时被排除：")
        if summary.infinite_turnover_count > 0:
            lines.append(f"  - {summary.infinite_turnover_count} 个SKU因周转天数为无穷大被排除")
        if summary.negative_turnover_count > 0:
            lines.append(f"  - {summary.negative_turnover_count} 个SKU因周转天数为负数被排除")

    alert_headers = ["预警类型", "数量", "占比"]
    alert_rows = [
        ["正常商品", f"{summary.normal_count} 个", f"{summary.normal_count/summary.total_sku*100:.1f}%"],
        ["呆滞商品", f"{summary.sluggish_count} 个", f"{summary.sluggish_ratio*100:.1f}%"],
        ["缺货风险", f"{summary.stockout_risk_count} 个", f"{summary.stockout_risk_ratio*100:.1f}%"],
        ["数据异常", f"{summary.data_anomaly_count} 个", f"{summary.data_anomaly_ratio*100:.1f}%"],
    ]
    lines.append("\n【预警分布】")
    lines.append(create_table(alert_headers, alert_rows, align=['<', '>', '>']))

    special_headers = ["特殊情况", "数量", "说明"]
    special_rows = []
    if summary.infinite_turnover_count > 0:
        special_rows.append(["无穷大周转天数", f"{summary.infinite_turnover_count} 个", "销售预测为零"])
    if summary.negative_turnover_count > 0:
        special_rows.append(["负周转天数", f"{summary.negative_turnover_count} 个", ""])
    if summary.negative_inventory_count > 0:
        special_rows.append(["负库存数量", f"{summary.negative_inventory_count} 个", ""])
    if summary.zero_sales_count > 0:
        special_rows.append(["零销售预测", f"{summary.zero_sales_count} 个", ""])
    if summary.negative_sales_count > 0:
        special_rows.append(["负销售预测", f"{summary.negative_sales_count} 个", ""])
    if summary.zero_safety_stock_count > 0:
        special_rows.append(["零/负安全库存", f"{summary.zero_safety_stock_count} 个", ""])

    if special_rows:
        lines.append("\n【特殊情况统计】")
        lines.append(create_table(special_headers, special_rows))

    lines.append("\n【高风险SKU详情】")

    if report_data['sluggish_items']:
        lines.append(f"\n【呆滞品 (高库存低周转)】 - {len(report_data['sluggish_items'])} 个")
        sluggish_headers = ["SKU ID", "商品名称", "周转天数", "安全库存", "库存金额", "风险评分"]
        sluggish_rows = []
        for item in report_data['sluggish_items']:
            sluggish_rows.append([
                item.sku_data.sku_id,
                item.sku_data.sku_name[:20],
                format_turnover_days(item.inventory_turnover_days),
                f"{item.sku_data.safety_stock_days:.0f} 天",
                f"{item.inventory_amount:,.2f} 元",
                f"{item.risk_score:.2f}"
            ])
        lines.append(create_table(sluggish_headers, sluggish_rows))

    if report_data['stockout_items']:
        lines.append(f"\n【缺货风险品 (低库存高销量)】 - {len(report_data['stockout_items'])} 个")
        stockout_headers = ["SKU ID", "商品名称", "周转天数", "安全库存", "日均销量", "风险评分"]
        stockout_rows = []
        for item in report_data['stockout_items']:
            stockout_rows.append([
                item.sku_data.sku_id,
                item.sku_data.sku_name[:20],
                f"{item.inventory_turnover_days:.1f} 天",
                f"{item.sku_data.safety_stock_days:.0f} 天",
                f"{item.daily_sales:.1f} 件/天",
                f"{item.risk_score:.2f}"
            ])
        lines.append(create_table(stockout_headers, stockout_rows))

    if report_data['anomaly_items']:
        lines.append(f"\n【数据异常】 - {len(report_data['anomaly_items'])} 个")
        anomaly_headers = ["SKU ID", "商品名称", "期末库存", "安全库存", "异常原因"]
        anomaly_rows = []
        for item in report_data['anomaly_items']:
            anomaly_reason = item.anomaly_reason if item.anomaly_reason else "未知异常"
            anomaly_rows.append([
                item.sku_data.sku_id,
                item.sku_data.sku_name[:20],
                f"{item.ending_inventory:,.0f} 件",
                f"{item.sku_data.safety_stock_days:.0f} 天",
                anomaly_reason[:40]
            ])
        lines.append(create_table(anomaly_headers, anomaly_rows))

    lines.append("\n" + "=" * 70)

    return "\n".join(lines)


def generate_markdown_report(report_data: Dict[str, Any]) -> str:
    summary = report_data['summary']
    total_valid_for_avg = report_data['total_valid_for_avg']

    lines = []
    lines.append("# 库存预警分析报告")
    lines.append("")

    lines.append("## 基本统计")
    basic_headers = ["统计项", "数值"]
    basic_rows = [
        ["总SKU数量", f"{summary.total_sku} 个"],
        ["总库存量", f"{summary.total_inventory:,.0f} 件"],
        ["总库存金额", f"{summary.total_inventory_amount:,.2f} 元"],
        ["总日均销量", f"{summary.total_daily_sales:,.1f} 件/天"],
    ]
    lines.append(create_markdown_table(basic_headers, basic_rows))
    lines.append("")

    lines.append("## 平均周转天数")
    avg_headers = ["统计项", "数值"]
    avg_rows = [
        ["平均周转天数", f"{summary.avg_turnover_days:.1f} 天"],
        ["有效计算SKU数量", f"{total_valid_for_avg} 个"],
    ]
    lines.append(create_markdown_table(avg_headers, avg_rows))

    if summary.infinite_turnover_count > 0 or summary.negative_turnover_count > 0:
        lines.append("")
        lines.append("**⚠ 以下SKU在计算平均值时被排除：**")
        if summary.infinite_turnover_count > 0:
            lines.append(f"- {summary.infinite_turnover_count} 个SKU因周转天数为无穷大被排除")
        if summary.negative_turnover_count > 0:
            lines.append(f"- {summary.negative_turnover_count} 个SKU因周转天数为负数被排除")
    lines.append("")

    lines.append("## 预警分布")
    alert_headers = ["预警类型", "数量", "占比"]
    alert_rows = [
        ["正常商品", f"{summary.normal_count} 个", f"{summary.normal_count/summary.total_sku*100:.1f}%"],
        ["呆滞商品", f"{summary.sluggish_count} 个", f"{summary.sluggish_ratio*100:.1f}%"],
        ["缺货风险", f"{summary.stockout_risk_count} 个", f"{summary.stockout_risk_ratio*100:.1f}%"],
        ["数据异常", f"{summary.data_anomaly_count} 个", f"{summary.data_anomaly_ratio*100:.1f}%"],
    ]
    lines.append(create_markdown_table(alert_headers, alert_rows))
    lines.append("")

    special_headers = ["特殊情况", "数量", "说明"]
    special_rows = []
    if summary.infinite_turnover_count > 0:
        special_rows.append(["无穷大周转天数", f"{summary.infinite_turnover_count} 个", "销售预测为零"])
    if summary.negative_turnover_count > 0:
        special_rows.append(["负周转天数", f"{summary.negative_turnover_count} 个", ""])
    if summary.negative_inventory_count > 0:
        special_rows.append(["负库存数量", f"{summary.negative_inventory_count} 个", ""])
    if summary.zero_sales_count > 0:
        special_rows.append(["零销售预测", f"{summary.zero_sales_count} 个", ""])
    if summary.negative_sales_count > 0:
        special_rows.append(["负销售预测", f"{summary.negative_sales_count} 个", ""])
    if summary.zero_safety_stock_count > 0:
        special_rows.append(["零/负安全库存", f"{summary.zero_safety_stock_count} 个", ""])

    if special_rows:
        lines.append("## 特殊情况统计")
        lines.append(create_markdown_table(special_headers, special_rows))
        lines.append("")

    lines.append("## 高风险SKU详情")

    if report_data['sluggish_items']:
        lines.append("")
        lines.append(f"### 呆滞品 (高库存低周转) - {len(report_data['sluggish_items'])} 个")
        sluggish_headers = ["SKU ID", "商品名称", "周转天数", "安全库存", "库存金额", "风险评分"]
        sluggish_rows = []
        for item in report_data['sluggish_items']:
            sluggish_rows.append([
                item.sku_data.sku_id,
                item.sku_data.sku_name[:20],
                format_turnover_days(item.inventory_turnover_days),
                f"{item.sku_data.safety_stock_days:.0f} 天",
                f"{item.inventory_amount:,.2f} 元",
                f"{item.risk_score:.2f}"
            ])
        lines.append(create_markdown_table(sluggish_headers, sluggish_rows))

    if report_data['stockout_items']:
        lines.append("")
        lines.append(f"### 缺货风险品 (低库存高销量) - {len(report_data['stockout_items'])} 个")
        stockout_headers = ["SKU ID", "商品名称", "周转天数", "安全库存", "日均销量", "风险评分"]
        stockout_rows = []
        for item in report_data['stockout_items']:
            stockout_rows.append([
                item.sku_data.sku_id,
                item.sku_data.sku_name[:20],
                f"{item.inventory_turnover_days:.1f} 天",
                f"{item.sku_data.safety_stock_days:.0f} 天",
                f"{item.daily_sales:.1f} 件/天",
                f"{item.risk_score:.2f}"
            ])
        lines.append(create_markdown_table(stockout_headers, stockout_rows))

    if report_data['anomaly_items']:
        lines.append("")
        lines.append(f"### 数据异常 - {len(report_data['anomaly_items'])} 个")
        anomaly_headers = ["SKU ID", "商品名称", "期末库存", "安全库存", "异常原因"]
        anomaly_rows = []
        for item in report_data['anomaly_items']:
            anomaly_reason = item.anomaly_reason if item.anomaly_reason else "未知异常"
            anomaly_rows.append([
                item.sku_data.sku_id,
                item.sku_data.sku_name[:20],
                f"{item.ending_inventory:,.0f} 件",
                f"{item.sku_data.safety_stock_days:.0f} 天",
                anomaly_reason
            ])
        lines.append(create_markdown_table(anomaly_headers, anomaly_rows))

    return "\n".join(lines)


def generate_csv_report(report_data: Dict[str, Any]) -> str:
    summary = report_data['summary']
    total_valid_for_avg = report_data['total_valid_for_avg']

    lines = []

    lines.append("# 基本统计")
    basic_headers = ["统计项", "数值"]
    basic_rows = [
        ["总SKU数量", f"{summary.total_sku} 个"],
        ["总库存量", f"{summary.total_inventory:,.0f} 件"],
        ["总库存金额", f"{summary.total_inventory_amount:,.2f} 元"],
        ["总日均销量", f"{summary.total_daily_sales:,.1f} 件/天"],
    ]
    lines.append(create_csv(basic_headers, basic_rows))
    lines.append("")

    lines.append("# 平均周转天数")
    avg_headers = ["统计项", "数值"]
    avg_rows = [
        ["平均周转天数", f"{summary.avg_turnover_days:.1f} 天"],
        ["有效计算SKU数量", f"{total_valid_for_avg} 个"],
    ]
    if summary.infinite_turnover_count > 0:
        avg_rows.append(["排除（无穷大周转天数）", f"{summary.infinite_turnover_count} 个"])
    if summary.negative_turnover_count > 0:
        avg_rows.append(["排除（负周转天数）", f"{summary.negative_turnover_count} 个"])
    lines.append(create_csv(avg_headers, avg_rows))
    lines.append("")

    lines.append("# 预警分布")
    alert_headers = ["预警类型", "数量", "占比"]
    alert_rows = [
        ["正常商品", f"{summary.normal_count} 个", f"{summary.normal_count/summary.total_sku*100:.1f}%"],
        ["呆滞商品", f"{summary.sluggish_count} 个", f"{summary.sluggish_ratio*100:.1f}%"],
        ["缺货风险", f"{summary.stockout_risk_count} 个", f"{summary.stockout_risk_ratio*100:.1f}%"],
        ["数据异常", f"{summary.data_anomaly_count} 个", f"{summary.data_anomaly_ratio*100:.1f}%"],
    ]
    lines.append(create_csv(alert_headers, alert_rows))
    lines.append("")

    special_headers = ["特殊情况", "数量", "说明"]
    special_rows = []
    if summary.infinite_turnover_count > 0:
        special_rows.append(["无穷大周转天数", f"{summary.infinite_turnover_count} 个", "销售预测为零"])
    if summary.negative_turnover_count > 0:
        special_rows.append(["负周转天数", f"{summary.negative_turnover_count} 个", ""])
    if summary.negative_inventory_count > 0:
        special_rows.append(["负库存数量", f"{summary.negative_inventory_count} 个", ""])
    if summary.zero_sales_count > 0:
        special_rows.append(["零销售预测", f"{summary.zero_sales_count} 个", ""])
    if summary.negative_sales_count > 0:
        special_rows.append(["负销售预测", f"{summary.negative_sales_count} 个", ""])
    if summary.zero_safety_stock_count > 0:
        special_rows.append(["零/负安全库存", f"{summary.zero_safety_stock_count} 个", ""])

    if special_rows:
        lines.append("# 特殊情况统计")
        lines.append(create_csv(special_headers, special_rows))
        lines.append("")

    if report_data['sluggish_items']:
        lines.append("# 呆滞品 (高库存低周转)")
        sluggish_headers = ["SKU ID", "商品名称", "周转天数", "安全库存", "库存金额", "风险评分"]
        sluggish_rows = []
        for item in report_data['sluggish_items']:
            sluggish_rows.append([
                item.sku_data.sku_id,
                item.sku_data.sku_name,
                format_turnover_days(item.inventory_turnover_days),
                f"{item.sku_data.safety_stock_days:.0f} 天",
                f"{item.inventory_amount:,.2f} 元",
                f"{item.risk_score:.2f}"
            ])
        lines.append(create_csv(sluggish_headers, sluggish_rows))
        lines.append("")

    if report_data['stockout_items']:
        lines.append("# 缺货风险品 (低库存高销量)")
        stockout_headers = ["SKU ID", "商品名称", "周转天数", "安全库存", "日均销量", "风险评分"]
        stockout_rows = []
        for item in report_data['stockout_items']:
            stockout_rows.append([
                item.sku_data.sku_id,
                item.sku_data.sku_name,
                f"{item.inventory_turnover_days:.1f} 天",
                f"{item.sku_data.safety_stock_days:.0f} 天",
                f"{item.daily_sales:.1f} 件/天",
                f"{item.risk_score:.2f}"
            ])
        lines.append(create_csv(stockout_headers, stockout_rows))
        lines.append("")

    if report_data['anomaly_items']:
        lines.append("# 数据异常")
        anomaly_headers = ["SKU ID", "商品名称", "期末库存", "安全库存", "异常原因"]
        anomaly_rows = []
        for item in report_data['anomaly_items']:
            anomaly_reason = item.anomaly_reason if item.anomaly_reason else "未知异常"
            anomaly_rows.append([
                item.sku_data.sku_id,
                item.sku_data.sku_name,
                f"{item.ending_inventory:,.0f} 件",
                f"{item.sku_data.safety_stock_days:.0f} 天",
                anomaly_reason
            ])
        lines.append(create_csv(anomaly_headers, anomaly_rows))

    return "\n".join(lines)


def print_analysis_summary(analysis_list: List[SKUAnalysis], output_format: str = "table") -> str:
    report_data = generate_report_data(analysis_list)

    if output_format == "markdown":
        report = generate_markdown_report(report_data)
    elif output_format == "csv":
        report = generate_csv_report(report_data)
    else:
        report = generate_table_report(report_data)

    return report


def run_analysis(
    sku_count: int = 50,
    data_file: str = None,
    show_charts: bool = True,
    save_charts: bool = False,
    output_dir: str = "./output",
    sluggish_threshold: float = 1.5,
    stockout_threshold: float = 0.5,
    include_anomalies: bool = True,
    negative_inventory_as_anomaly: bool = True,
    zero_safety_stock_as_anomaly: bool = True,
    negative_sales_as_anomaly: bool = True,
    zero_sales_as_anomaly: bool = False,
    output_format: str = "table",
    output_file: str = None
):
    print("\n" + "=" * 70)
    print("库存周期预警工具启动")
    print("=" * 70)

    config = AnalysisConfig(
        sluggish_threshold=sluggish_threshold,
        stockout_threshold=stockout_threshold,
        negative_inventory_as_anomaly=negative_inventory_as_anomaly,
        zero_safety_stock_as_anomaly=zero_safety_stock_as_anomaly,
        negative_sales_as_anomaly=negative_sales_as_anomaly,
        zero_sales_as_anomaly=zero_sales_as_anomaly
    )

    print(f"\n【配置参数】")
    print(f"  呆滞品阈值: {config.sluggish_threshold} 倍安全库存天数")
    print(f"  缺货风险阈值: {config.stockout_threshold} 倍安全库存天数")
    print(f"  包含异常数据: {'是' if include_anomalies else '否'}")
    print(f"  负库存作为异常: {'是' if config.negative_inventory_as_anomaly else '否'}")
    print(f"  零/负安全库存作为异常: {'是' if config.zero_safety_stock_as_anomaly else '否'}")
    print(f"  负销售预测作为异常: {'是' if config.negative_sales_as_anomaly else '否'}")
    print(f"  零销售预测作为异常: {'是' if config.zero_sales_as_anomaly else '否'} (默认: 否，标记为呆滞品)")
    print(f"  输出格式: {output_format}")
    if output_file:
        print(f"  输出文件: {output_file}")

    if data_file and os.path.exists(data_file):
        print(f"\n从文件加载数据: {data_file}")
        generator = SKUDataGenerator()
        sku_list = generator.load_from_csv(data_file)
    else:
        print(f"\n生成测试数据: {sku_count} 个SKU")
        generator = SKUDataGenerator()
        sku_list = generator.generate_batch(sku_count, include_anomalies=include_anomalies)

        if save_charts or output_file:
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
            data_path = os.path.join(output_dir, "sku_data.csv")
            generator.save_to_csv(sku_list, data_path)

    print(f"\n开始分析 {len(sku_list)} 个SKU...")
    analyzer = InventoryAnalyzer(config=config)
    analysis_list = analyzer.analyze_batch(sku_list)

    report = print_analysis_summary(analysis_list, output_format)

    if output_file:
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        full_output_path = os.path.join(output_dir, output_file)
        with open(full_output_path, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"\n报告已保存到: {full_output_path}")
    else:
        print(report)

    if show_charts or save_charts:
        print(f"\n生成可视化图表...")
        visualizer = InventoryVisualizer()

        save_path = None
        if save_charts:
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
            save_path = os.path.join(output_dir, "inventory_bubble_chart.png")

        visualizer.create_bubble_chart(
            analysis_list,
            title=f'库存周转天数与日均销量分析 ({len(sku_list)}个SKU)',
            save_path=save_path,
            show=show_charts,
            show_infinite_items=True
        )

        visualizer.create_summary_chart(
            analysis_list,
            save_path=save_path,
            show=show_charts
        )

    print("\n" + "=" * 70)
    print("分析完成！")
    print("=" * 70)

    return analysis_list


def main():
    parser = argparse.ArgumentParser(description='库存周期预警工具')
    parser.add_argument(
        '--count', '-c',
        type=int,
        default=50,
        help='生成的SKU数量 (默认: 50)'
    )
    parser.add_argument(
        '--data', '-d',
        type=str,
        default=None,
        help='从CSV文件加载数据 (默认: 不加载，自动生成)'
    )
    parser.add_argument(
        '--no-show',
        action='store_true',
        help='不显示图表 (默认: 显示)'
    )
    parser.add_argument(
        '--save', '-s',
        action='store_true',
        help='保存图表和数据到output目录 (默认: 不保存)'
    )
    parser.add_argument(
        '--output', '-o',
        type=str,
        default='./output',
        help='输出目录 (默认: ./output)'
    )
    parser.add_argument(
        '--output-format',
        type=str,
        choices=['table', 'csv', 'markdown'],
        default='table',
        help='输出格式 (默认: table, 可选: table, csv, markdown)'
    )
    parser.add_argument(
        '--output-file',
        type=str,
        default=None,
        help='输出文件名 (默认: 不保存到文件，只打印到屏幕)'
    )
    parser.add_argument(
        '--sluggish-threshold',
        type=float,
        default=1.5,
        help='呆滞品阈值 (周转天数/安全库存天数，默认: 1.5)'
    )
    parser.add_argument(
        '--stockout-threshold',
        type=float,
        default=0.5,
        help='缺货风险阈值 (周转天数/安全库存天数，默认: 0.5)'
    )
    parser.add_argument(
        '--no-anomalies',
        action='store_true',
        help='生成数据时不包含异常数据 (默认: 包含)'
    )
    parser.add_argument(
        '--no-negative-inventory-anomaly',
        action='store_true',
        help='不将负库存标记为数据异常 (默认: 标记为异常)'
    )
    parser.add_argument(
        '--no-zero-safety-stock-anomaly',
        action='store_true',
        help='不将零/负安全库存标记为数据异常 (默认: 标记为异常)'
    )
    parser.add_argument(
        '--no-negative-sales-anomaly',
        action='store_true',
        help='不将负销售预测标记为数据异常 (默认: 标记为异常)'
    )
    parser.add_argument(
        '--zero-sales-as-anomaly',
        action='store_true',
        help='将零销售预测标记为数据异常 (默认: 否，标记为呆滞品)'
    )

    args = parser.parse_args()

    run_analysis(
        sku_count=args.count,
        data_file=args.data,
        show_charts=not args.no_show,
        save_charts=args.save,
        output_dir=args.output,
        sluggish_threshold=args.sluggish_threshold,
        stockout_threshold=args.stockout_threshold,
        include_anomalies=not args.no_anomalies,
        negative_inventory_as_anomaly=not args.no_negative_inventory_anomaly,
        zero_safety_stock_as_anomaly=not args.no_zero_safety_stock_anomaly,
        negative_sales_as_anomaly=not args.no_negative_sales_anomaly,
        zero_sales_as_anomaly=args.zero_sales_as_anomaly,
        output_format=args.output_format,
        output_file=args.output_file
    )


if __name__ == '__main__':
    main()
