#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
库存周期预警工具
- 读取各SKU的库存数据和销售预测数据
- 计算库存周转天数并与安全库存天数对比
- 生成气泡图，标注高风险SKU
- 自动生成测试数据覆盖各种场景
"""

import argparse
import os
from typing import List

from core import InventoryAnalyzer, SKUAnalysis, AlertType
from data_generator import SKUDataGenerator
from visualizer import InventoryVisualizer


def print_analysis_summary(analysis_list: List[SKUAnalysis]):
    print("=" * 60)
    print("库存预警分析报告")
    print("=" * 60)

    analyzer = InventoryAnalyzer()
    summary = analyzer.get_summary_statistics(analysis_list)

    print(f"\n【基本统计】")
    print(f"  总SKU数量: {summary['total_sku']}")
    print(f"  总库存量: {summary['total_inventory']:,.0f} 件")
    print(f"  总库存金额: {summary['total_inventory_amount']:,.2f} 元")
    print(f"  总日均销量: {summary['total_daily_sales']:,.1f} 件/天")
    print(f"  平均周转天数: {summary['avg_turnover_days']:.1f} 天")

    print(f"\n【预警分布】")
    print(f"  正常商品: {summary['normal_count']} 个 ({summary['normal_count']/summary['total_sku']*100:.1f}%)")
    print(f"  呆滞商品: {summary['sluggish_count']} 个 ({summary['sluggish_ratio']*100:.1f}%)")
    print(f"  缺货风险: {summary['stockout_risk_count']} 个 ({summary['stockout_risk_ratio']*100:.1f}%)")

    print(f"\n【高风险SKU详情】")

    sluggish_items = [a for a in analysis_list if a.alert_type == AlertType.SLUGGISH]
    stockout_items = [a for a in analysis_list if a.alert_type == AlertType.STOCKOUT_RISK]

    if sluggish_items:
        print(f"\n  【呆滞品 (高库存低周转)】 - {len(sluggish_items)} 个")
        print(f"  {'SKU ID':<12} {'商品名称':<20} {'周转天数':<12} {'安全库存':<12} {'库存金额':<15} {'风险评分':<10}")
        print("-" * 85)
        for item in sorted(sluggish_items, key=lambda x: x.risk_score, reverse=True):
            turnover_str = "∞" if item.inventory_turnover_days == float('inf') else f"{item.inventory_turnover_days:.1f}"
            print(f"  {item.sku_data.sku_id:<12} {item.sku_data.sku_name[:18]:<20} {turnover_str:<12} "
                  f"{item.sku_data.safety_stock_days:<12.0f} {item.inventory_amount:,.2f} 元  {item.risk_score:.2f}")

    if stockout_items:
        print(f"\n  【缺货风险品 (低库存高销量)】 - {len(stockout_items)} 个")
        print(f"  {'SKU ID':<12} {'商品名称':<20} {'周转天数':<12} {'安全库存':<12} {'日均销量':<12} {'风险评分':<10}")
        print("-" * 85)
        for item in sorted(stockout_items, key=lambda x: x.risk_score, reverse=True):
            print(f"  {item.sku_data.sku_id:<12} {item.sku_data.sku_name[:18]:<20} {item.inventory_turnover_days:.1f} 天    "
                  f"{item.sku_data.safety_stock_days:<12.0f} {item.daily_sales:.1f} 件/天    {item.risk_score:.2f}")

    print("\n" + "=" * 60)


def run_analysis(
    sku_count: int = 50,
    data_file: str = None,
    show_charts: bool = True,
    save_charts: bool = False,
    output_dir: str = "./output"
):
    print("\n" + "=" * 60)
    print("库存周期预警工具启动")
    print("=" * 60)

    if data_file and os.path.exists(data_file):
        print(f"\n从文件加载数据: {data_file}")
        generator = SKUDataGenerator()
        sku_list = generator.load_from_csv(data_file)
    else:
        print(f"\n生成测试数据: {sku_count} 个SKU")
        generator = SKUDataGenerator()
        sku_list = generator.generate_batch(sku_count)

        if save_charts:
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
            data_path = os.path.join(output_dir, "sku_data.csv")
            generator.save_to_csv(sku_list, data_path)

    print(f"\n开始分析 {len(sku_list)} 个SKU...")
    analyzer = InventoryAnalyzer()
    analysis_list = analyzer.analyze_batch(sku_list)

    print_analysis_summary(analysis_list)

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
            show=show_charts
        )

        visualizer.create_summary_chart(
            analysis_list,
            save_path=save_path,
            show=show_charts
        )

    print("\n" + "=" * 60)
    print("分析完成！")
    print("=" * 60)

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

    args = parser.parse_args()

    run_analysis(
        sku_count=args.count,
        data_file=args.data,
        show_charts=not args.no_show,
        save_charts=args.save,
        output_dir=args.output
    )


if __name__ == '__main__':
    main()
