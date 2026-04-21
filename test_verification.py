#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
库存预警工具验证脚本
用于验证核心逻辑的正确性，包括：
1. 库存周转天数计算
2. 预警类型判断逻辑
3. 数据生成器的正确性
4. 汇总统计功能
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import InventoryAnalyzer, SKUData, AlertType, SKUAnalysis
from data_generator import SKUDataGenerator


def test_inventory_turnover_calculation():
    print("=" * 60)
    print("测试1: 库存周转天数计算验证")
    print("=" * 60)

    analyzer = InventoryAnalyzer()
    all_passed = True

    test_cases = [
        {
            "name": "正常周转计算",
            "sku": SKUData(
                sku_id="TEST001",
                sku_name="测试商品1",
                initial_inventory=100,
                inbound_quantity=50,
                outbound_quantity=80,
                sales_forecast=300,
                unit_price=100,
                safety_stock_days=15
            ),
            "expected": {
                "ending_inventory": 70,
                "daily_sales": 10,
                "turnover_days": 7
            }
        },
        {
            "name": "高库存低周转（呆滞品场景）",
            "sku": SKUData(
                sku_id="TEST002",
                sku_name="测试商品2",
                initial_inventory=1000,
                inbound_quantity=200,
                outbound_quantity=100,
                sales_forecast=60,
                unit_price=200,
                safety_stock_days=15
            ),
            "expected": {
                "ending_inventory": 1100,
                "daily_sales": 2,
                "turnover_days": 550
            }
        },
        {
            "name": "低库存高销量（缺货风险场景）",
            "sku": SKUData(
                sku_id="TEST003",
                sku_name="测试商品3",
                initial_inventory=50,
                inbound_quantity=100,
                outbound_quantity=120,
                sales_forecast=900,
                unit_price=50,
                safety_stock_days=20
            ),
            "expected": {
                "ending_inventory": 30,
                "daily_sales": 30,
                "turnover_days": 1
            }
        },
        {
            "name": "零销售预测（极端呆滞场景）",
            "sku": SKUData(
                sku_id="TEST004",
                sku_name="测试商品4",
                initial_inventory=500,
                inbound_quantity=0,
                outbound_quantity=0,
                sales_forecast=0,
                unit_price=100,
                safety_stock_days=15
            ),
            "expected": {
                "ending_inventory": 500,
                "daily_sales": 0,
                "turnover_days": float('inf')
            }
        },
        {
            "name": "负库存计算",
            "sku": SKUData(
                sku_id="TEST005",
                sku_name="测试商品5",
                initial_inventory=100,
                inbound_quantity=50,
                outbound_quantity=200,
                sales_forecast=300,
                unit_price=100,
                safety_stock_days=15
            ),
            "expected": {
                "ending_inventory": -50,
                "daily_sales": 10,
                "turnover_days": -5
            }
        }
    ]

    for i, case in enumerate(test_cases):
        result = analyzer.analyze_sku(case["sku"])

        tests_passed = True
        print(f"\n测试用例 {i+1}: {case['name']}")
        print(f"  SKU: {case['sku'].sku_id} - {case['sku'].sku_name}")

        if result.ending_inventory == case["expected"]["ending_inventory"]:
            print(f"  ✓ 期末库存: {result.ending_inventory} (预期: {case['expected']['ending_inventory']})")
        else:
            print(f"  ✗ 期末库存: {result.ending_inventory} (预期: {case['expected']['ending_inventory']})")
            tests_passed = False
            all_passed = False

        if result.daily_sales == case["expected"]["daily_sales"]:
            print(f"  ✓ 日均销量: {result.daily_sales} (预期: {case['expected']['daily_sales']})")
        else:
            print(f"  ✗ 日均销量: {result.daily_sales} (预期: {case['expected']['daily_sales']})")
            tests_passed = False
            all_passed = False

        if result.inventory_turnover_days == case["expected"]["turnover_days"]:
            turnover_str = "∞" if result.inventory_turnover_days == float('inf') else str(result.inventory_turnover_days)
            expected_str = "∞" if case['expected']['turnover_days'] == float('inf') else str(case['expected']['turnover_days'])
            print(f"  ✓ 周转天数: {turnover_str} (预期: {expected_str})")
        else:
            turnover_str = "∞" if result.inventory_turnover_days == float('inf') else str(result.inventory_turnover_days)
            expected_str = "∞" if case['expected']['turnover_days'] == float('inf') else str(case['expected']['turnover_days'])
            print(f"  ✗ 周转天数: {turnover_str} (预期: {expected_str})")
            tests_passed = False
            all_passed = False

        if tests_passed:
            print(f"  状态: 通过 ✓")
        else:
            print(f"  状态: 失败 ✗")

    status = "通过 ✓" if all_passed else "失败 ✗"
    print(f"\n测试1结果: {status}")
    return all_passed


def test_alert_type_detection():
    print("\n" + "=" * 60)
    print("测试2: 预警类型判断逻辑验证")
    print("=" * 60)

    analyzer = InventoryAnalyzer()
    all_passed = True

    test_cases = [
        {
            "name": "正常商品（周转天数在安全范围内）",
            "sku": SKUData(
                sku_id="ALERT001",
                sku_name="正常商品",
                initial_inventory=200,
                inbound_quantity=100,
                outbound_quantity=150,
                sales_forecast=300,
                unit_price=100,
                safety_stock_days=15
            ),
            "expected_alert": AlertType.NORMAL,
            "description": "周转天数15天 = 安全库存15天，应该为正常"
        },
        {
            "name": "呆滞品（高库存低周转）",
            "sku": SKUData(
                sku_id="ALERT002",
                sku_name="呆滞商品",
                initial_inventory=1000,
                inbound_quantity=200,
                outbound_quantity=100,
                sales_forecast=60,
                unit_price=200,
                safety_stock_days=15
            ),
            "expected_alert": AlertType.SLUGGISH,
            "description": "周转天数550天 >> 安全库存15天*1.5，应该为呆滞"
        },
        {
            "name": "缺货风险品（低库存高销量）",
            "sku": SKUData(
                sku_id="ALERT003",
                sku_name="缺货风险商品",
                initial_inventory=50,
                inbound_quantity=100,
                outbound_quantity=120,
                sales_forecast=900,
                unit_price=50,
                safety_stock_days=20
            ),
            "expected_alert": AlertType.STOCKOUT_RISK,
            "description": "周转天数1天 << 安全库存20天*0.5，应该为缺货风险"
        },
        {
            "name": "零销售的呆滞品",
            "sku": SKUData(
                sku_id="ALERT004",
                sku_name="零销售商品",
                initial_inventory=500,
                inbound_quantity=0,
                outbound_quantity=0,
                sales_forecast=0,
                unit_price=100,
                safety_stock_days=15
            ),
            "expected_alert": AlertType.SLUGGISH,
            "description": "销售预测为0，周转天数无穷大，应该为呆滞"
        },
        {
            "name": "边界测试：刚好1.5倍安全库存",
            "sku": SKUData(
                sku_id="ALERT005",
                sku_name="边界测试1",
                initial_inventory=400,
                inbound_quantity=0,
                outbound_quantity=0,
                sales_forecast=400,
                unit_price=100,
                safety_stock_days=20
            ),
            "expected_alert": AlertType.SLUGGISH,
            "description": "周转天数30天 = 安全库存20天*1.5（呆滞阈值边界），应该为呆滞"
        },
        {
            "name": "边界测试：刚好0.5倍安全库存",
            "sku": SKUData(
                sku_id="ALERT006",
                sku_name="边界测试2",
                initial_inventory=200,
                inbound_quantity=0,
                outbound_quantity=0,
                sales_forecast=600,
                unit_price=100,
                safety_stock_days=20
            ),
            "expected_alert": AlertType.STOCKOUT_RISK,
            "description": "周转天数10天 = 安全库存20天*0.5（缺货阈值边界），应该为缺货风险"
        },
        {
            "name": "边界测试：略高于0.5倍安全库存",
            "sku": SKUData(
                sku_id="ALERT007",
                sku_name="边界测试3",
                initial_inventory=210,
                inbound_quantity=0,
                outbound_quantity=0,
                sales_forecast=600,
                unit_price=100,
                safety_stock_days=20
            ),
            "expected_alert": AlertType.NORMAL,
            "description": "周转天数10.5天 = 安全库存20天*0.525（略高于缺货阈值），应该为正常"
        }
    ]

    for i, case in enumerate(test_cases):
        result = analyzer.analyze_sku(case["sku"])

        print(f"\n测试用例 {i+1}: {case['name']}")
        print(f"  描述: {case['description']}")
        print(f"  周转天数: {result.inventory_turnover_days if result.inventory_turnover_days != float('inf') else '∞'} 天")
        print(f"  安全库存天数: {case['sku'].safety_stock_days} 天")
        print(f"  周转比: {result.inventory_turnover_days / case['sku'].safety_stock_days if result.inventory_turnover_days != float('inf') else '∞'}")

        if result.alert_type == case["expected_alert"]:
            print(f"  ✓ 预警类型: {result.alert_type.value} (预期: {case['expected_alert'].value})")
            print(f"  状态: 通过 ✓")
        else:
            print(f"  ✗ 预警类型: {result.alert_type.value} (预期: {case['expected_alert'].value})")
            print(f"  状态: 失败 ✗")
            all_passed = False

    status = "通过 ✓" if all_passed else "失败 ✗"
    print(f"\n测试2结果: {status}")
    return all_passed


def test_data_generator():
    print("\n" + "=" * 60)
    print("测试3: 数据生成器验证")
    print("=" * 60)

    all_passed = True

    print(f"\n生成50个SKU进行验证...")
    generator = SKUDataGenerator()
    sku_list = generator.generate_batch(50)

    print(f"\n【数据完整性检查】")
    if len(sku_list) == 50:
        print(f"  ✓ 生成的SKU数量: {len(sku_list)} (预期: 50)")
    else:
        print(f"  ✗ 生成的SKU数量: {len(sku_list)} (预期: 50)")
        all_passed = False

    unique_ids = set()
    valid_prices = True
    valid_inventory = True

    for sku in sku_list:
        if sku.sku_id in unique_ids:
            print(f"  ✗ 发现重复的SKU ID: {sku.sku_id}")
            all_passed = False
        unique_ids.add(sku.sku_id)

        if sku.unit_price <= 0:
            print(f"  ✗ SKU {sku.sku_id} 的单价无效: {sku.unit_price}")
            valid_prices = False

        if sku.initial_inventory < 0 or sku.inbound_quantity < 0 or sku.outbound_quantity < 0:
            print(f"  ✗ SKU {sku.sku_id} 的库存数据为负数")
            valid_inventory = False

    if valid_prices:
        print(f"  ✓ 所有SKU的单价均为正数")
    else:
        all_passed = False

    if valid_inventory:
        print(f"  ✓ 所有SKU的库存数据均为非负数")
    else:
        all_passed = False

    print(f"\n【场景覆盖验证】")
    analyzer = InventoryAnalyzer()
    analysis_list = analyzer.analyze_batch(sku_list)

    normal_count = sum(1 for a in analysis_list if a.alert_type == AlertType.NORMAL)
    sluggish_count = sum(1 for a in analysis_list if a.alert_type == AlertType.SLUGGISH)
    stockout_count = sum(1 for a in analysis_list if a.alert_type == AlertType.STOCKOUT_RISK)

    print(f"  正常商品: {normal_count} 个 ({normal_count/50*100:.1f}%)")
    print(f"  呆滞商品: {sluggish_count} 个 ({sluggish_count/50*100:.1f}%)")
    print(f"  缺货风险: {stockout_count} 个 ({stockout_count/50*100:.1f}%)")

    if sluggish_count >= 5:
        print(f"  ✓ 呆滞品场景覆盖良好 (预期约12个，实际 {sluggish_count} 个)")
    else:
        print(f"  ⚠ 呆滞品数量较少: {sluggish_count} 个")

    if stockout_count >= 3:
        print(f"  ✓ 缺货风险场景覆盖良好 (预期约8个，实际 {stockout_count} 个)")
    else:
        print(f"  ⚠ 缺货风险数量较少: {stockout_count} 个")

    if sluggish_count > 0 and stockout_count > 0:
        print(f"  ✓ 所有场景均已覆盖")
    else:
        print(f"  ✗ 场景覆盖不完整")
        all_passed = False

    print(f"\n【CSV读写验证】")
    import tempfile
    import os

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        temp_filename = f.name

    try:
        generator.save_to_csv(sku_list, temp_filename)
        print(f"  ✓ 数据成功保存到临时文件")

        loaded_sku_list = generator.load_from_csv(temp_filename)
        print(f"  ✓ 数据成功从临时文件加载")

        if len(loaded_sku_list) == len(sku_list):
            print(f"  ✓ 加载的数据数量匹配: {len(loaded_sku_list)} 个")
        else:
            print(f"  ✗ 数据数量不匹配: 原始 {len(sku_list)}, 加载 {len(loaded_sku_list)}")
            all_passed = False

        original_first = sku_list[0]
        loaded_first = loaded_sku_list[0]

        if (original_first.sku_id == loaded_first.sku_id and
            original_first.initial_inventory == loaded_first.initial_inventory and
            original_first.unit_price == loaded_first.unit_price):
            print(f"  ✓ 数据内容一致 (第一个SKU验证通过)")
        else:
            print(f"  ✗ 数据内容不一致")
            all_passed = False

    finally:
        if os.path.exists(temp_filename):
            os.unlink(temp_filename)

    status = "通过 ✓" if all_passed else "失败 ✗"
    print(f"\n测试3结果: {status}")
    return all_passed


def test_summary_statistics():
    print("\n" + "=" * 60)
    print("测试4: 汇总统计功能验证")
    print("=" * 60)

    all_passed = True

    test_skus = [
        SKUData(
            sku_id=f"STAT{i:03d}",
            sku_name=f"统计测试商品{i}",
            initial_inventory=100 * i,
            inbound_quantity=50 * i,
            outbound_quantity=30 * i,
            sales_forecast=300 * i,
            unit_price=100,
            safety_stock_days=15
        ) for i in range(1, 6)
    ]

    analyzer = InventoryAnalyzer()
    analysis_list = analyzer.analyze_batch(test_skus)
    summary = analyzer.get_summary_statistics(analysis_list)

    print(f"\n【统计值验证】")
    expected_total_sku = 5
    if summary['total_sku'] == expected_total_sku:
        print(f"  ✓ 总SKU数量: {summary['total_sku']} (预期: {expected_total_sku})")
    else:
        print(f"  ✗ 总SKU数量: {summary['total_sku']} (预期: {expected_total_sku})")
        all_passed = False

    expected_total_inventory = sum(
        s.initial_inventory + s.inbound_quantity - s.outbound_quantity
        for s in test_skus
    )
    if summary['total_inventory'] == expected_total_inventory:
        print(f"  ✓ 总库存量: {summary['total_inventory']} (预期: {expected_total_inventory})")
    else:
        print(f"  ✗ 总库存量: {summary['total_inventory']} (预期: {expected_total_inventory})")
        all_passed = False

    expected_total_amount = expected_total_inventory * 100
    if summary['total_inventory_amount'] == expected_total_amount:
        print(f"  ✓ 总库存金额: {summary['total_inventory_amount']} (预期: {expected_total_amount})")
    else:
        print(f"  ✗ 总库存金额: {summary['total_inventory_amount']} (预期: {expected_total_amount})")
        all_passed = False

    expected_daily_sales = sum(s.sales_forecast / 30 for s in test_skus)
    if abs(summary['total_daily_sales'] - expected_daily_sales) < 0.001:
        print(f"  ✓ 总日均销量: {summary['total_daily_sales']:.1f} (预期: {expected_daily_sales:.1f})")
    else:
        print(f"  ✗ 总日均销量: {summary['total_daily_sales']:.1f} (预期: {expected_daily_sales:.1f})")
        all_passed = False

    print(f"\n【详细统计输出】")
    print(f"  总SKU数量: {summary['total_sku']}")
    print(f"  正常商品: {summary['normal_count']} ({summary['normal_count']/summary['total_sku']*100:.1f}%)")
    print(f"  呆滞商品: {summary['sluggish_count']} ({summary['sluggish_ratio']*100:.1f}%)")
    print(f"  缺货风险: {summary['stockout_risk_count']} ({summary['stockout_risk_ratio']*100:.1f}%)")
    print(f"  平均周转天数: {summary['avg_turnover_days']:.1f} 天")

    status = "通过 ✓" if all_passed else "失败 ✗"
    print(f"\n测试4结果: {status}")
    return all_passed


def run_all_tests():
    print("\n" + "=" * 60)
    print("库存预警工具 - 完整验证测试")
    print("=" * 60)

    results = []

    results.append(("库存周转天数计算", test_inventory_turnover_calculation()))
    results.append(("预警类型判断逻辑", test_alert_type_detection()))
    results.append(("数据生成器", test_data_generator()))
    results.append(("汇总统计功能", test_summary_statistics()))

    print("\n" + "=" * 60)
    print("测试汇总")
    print("=" * 60)

    all_passed = True
    for name, passed in results:
        status = "✓ 通过" if passed else "✗ 失败"
        print(f"  {name}: {status}")
        if not passed:
            all_passed = False

    print("\n" + "-" * 60)
    if all_passed:
        print("所有测试通过！ ✓")
    else:
        print("部分测试失败，请检查逻辑！ ✗")
    print("=" * 60)

    return all_passed


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
