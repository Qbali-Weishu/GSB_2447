#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
库存预警工具验证脚本
用于验证核心逻辑的正确性，包括：
1. 库存周转天数计算
2. 预警类型判断逻辑
3. 数据生成器的正确性
4. 汇总统计功能
5. 边界情况测试（负库存、零销售、零安全库存等）
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import InventoryAnalyzer, SKUData, AlertType, SKUAnalysis, AnalysisConfig, SummaryStatistics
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
                "daily_sales": 10.0,
                "turnover_days": 7.0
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
                "daily_sales": 2.0,
                "turnover_days": 550.0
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
                "daily_sales": 30.0,
                "turnover_days": 1.0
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
                "daily_sales": 0.0,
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
                "daily_sales": 10.0,
                "turnover_days": -5.0
            }
        },
        {
            "name": "负销售预测",
            "sku": SKUData(
                sku_id="TEST006",
                sku_name="测试商品6",
                initial_inventory=200,
                inbound_quantity=50,
                outbound_quantity=100,
                sales_forecast=-100,
                unit_price=100,
                safety_stock_days=15
            ),
            "expected": {
                "ending_inventory": 150,
                "daily_sales": 0.0,
                "turnover_days": float('inf')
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

        if case['sku'].safety_stock_days > 0:
            if result.inventory_turnover_days != float('inf'):
                print(f"  周转比: {result.inventory_turnover_days / case['sku'].safety_stock_days}")
            else:
                print(f"  周转比: ∞")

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


def test_data_anomaly_detection():
    print("\n" + "=" * 60)
    print("测试3: 数据异常检测验证")
    print("=" * 60)

    analyzer = InventoryAnalyzer()
    all_passed = True

    test_cases = [
        {
            "name": "负库存异常",
            "sku": SKUData(
                sku_id="ANOMALY001",
                sku_name="负库存商品",
                initial_inventory=100,
                inbound_quantity=50,
                outbound_quantity=200,
                sales_forecast=300,
                unit_price=100,
                safety_stock_days=15
            ),
            "expected_alert": AlertType.DATA_ANOMALY,
            "expected_reason_contains": "负库存",
            "description": "期末库存为负，应该标记为数据异常"
        },
        {
            "name": "零安全库存异常",
            "sku": SKUData(
                sku_id="ANOMALY002",
                sku_name="零安全库存商品",
                initial_inventory=200,
                inbound_quantity=50,
                outbound_quantity=100,
                sales_forecast=300,
                unit_price=100,
                safety_stock_days=0
            ),
            "expected_alert": AlertType.DATA_ANOMALY,
            "expected_reason_contains": "安全库存",
            "description": "安全库存天数为0，应该标记为数据异常"
        },
        {
            "name": "负安全库存异常",
            "sku": SKUData(
                sku_id="ANOMALY003",
                sku_name="负安全库存商品",
                initial_inventory=200,
                inbound_quantity=50,
                outbound_quantity=100,
                sales_forecast=300,
                unit_price=100,
                safety_stock_days=-10
            ),
            "expected_alert": AlertType.DATA_ANOMALY,
            "expected_reason_contains": "安全库存",
            "description": "安全库存天数为负，应该标记为数据异常"
        },
        {
            "name": "负库存+零安全库存双异常",
            "sku": SKUData(
                sku_id="ANOMALY004",
                sku_name="双异常商品",
                initial_inventory=50,
                inbound_quantity=20,
                outbound_quantity=100,
                sales_forecast=300,
                unit_price=100,
                safety_stock_days=0
            ),
            "expected_alert": AlertType.DATA_ANOMALY,
            "expected_reason_contains": ["负库存", "安全库存"],
            "description": "同时存在负库存和零安全库存，应该标记为数据异常"
        },
        {
            "name": "负销售预测（零日均销售）",
            "sku": SKUData(
                sku_id="ANOMALY005",
                sku_name="负销售预测商品",
                initial_inventory=200,
                inbound_quantity=50,
                outbound_quantity=100,
                sales_forecast=-100,
                unit_price=100,
                safety_stock_days=15
            ),
            "expected_alert": AlertType.DATA_ANOMALY,
            "expected_reason_contains": "销售预测为负",
            "description": "负销售预测应该标记为数据异常"
        },
        {
            "name": "负入库量（退货场景）",
            "sku": SKUData(
                sku_id="ANOMALY006",
                sku_name="负入库商品",
                initial_inventory=500,
                inbound_quantity=-100,
                outbound_quantity=200,
                sales_forecast=300,
                unit_price=100,
                safety_stock_days=15
            ),
            "expected_alert": AlertType.NORMAL,
            "description": "负入库量（退货）是合法场景，不应该标记为数据异常"
        }
    ]

    for i, case in enumerate(test_cases):
        result = analyzer.analyze_sku(case["sku"])

        print(f"\n测试用例 {i+1}: {case['name']}")
        print(f"  描述: {case['description']}")
        print(f"  期末库存: {result.ending_inventory} 件")
        print(f"  安全库存天数: {case['sku'].safety_stock_days} 天")
        print(f"  销售预测: {case['sku'].sales_forecast} 件/月")
        if result.anomaly_reason:
            print(f"  异常原因: {result.anomaly_reason}")

        if result.alert_type == case["expected_alert"]:
            print(f"  ✓ 预警类型: {result.alert_type.value} (预期: {case['expected_alert'].value})")

            if "expected_reason_contains" in case:
                expected_reasons = case["expected_reason_contains"]
                if isinstance(expected_reasons, str):
                    expected_reasons = [expected_reasons]

                reason_checks = [reason in result.anomaly_reason for reason in expected_reasons]
                if all(reason_checks):
                    print(f"  ✓ 异常原因包含预期关键词")
                else:
                    print(f"  ⚠ 异常原因可能不完整")

            print(f"  状态: 通过 ✓")
        else:
            print(f"  ✗ 预警类型: {result.alert_type.value} (预期: {case['expected_alert'].value})")
            print(f"  状态: 失败 ✗")
            all_passed = False

    status = "通过 ✓" if all_passed else "失败 ✗"
    print(f"\n测试3结果: {status}")
    return all_passed


def test_configurable_thresholds():
    print("\n" + "=" * 60)
    print("测试4: 可配置阈值验证")
    print("=" * 60)

    all_passed = True

    sku = SKUData(
        sku_id="CONFIG001",
        sku_name="配置测试商品",
        initial_inventory=400,
        inbound_quantity=0,
        outbound_quantity=0,
        sales_forecast=400,
        unit_price=100,
        safety_stock_days=20
    )

    test_cases = [
        {
            "name": "默认阈值（1.5倍呆滞，0.5倍缺货）",
            "config": AnalysisConfig(sluggish_threshold=1.5, stockout_threshold=0.5),
            "expected_alert": AlertType.SLUGGISH,
            "description": "周转天数30天 = 20天*1.5，应该为呆滞"
        },
        {
            "name": "更严格的呆滞阈值（2.0倍）",
            "config": AnalysisConfig(sluggish_threshold=2.0, stockout_threshold=0.5),
            "expected_alert": AlertType.NORMAL,
            "description": "周转天数30天 < 20天*2.0，应该为正常"
        },
        {
            "name": "更严格的缺货阈值（0.3倍）",
            "config": AnalysisConfig(sluggish_threshold=1.5, stockout_threshold=0.3),
            "expected_alert": AlertType.SLUGGISH,
            "description": "周转天数30天 > 20天*1.5，应该为呆滞"
        },
        {
            "name": "关闭负库存作为异常",
            "config": AnalysisConfig(sluggish_threshold=1.5, stockout_threshold=0.5, negative_inventory_as_anomaly=False),
            "sku_override": SKUData(
                sku_id="CONFIG002",
                sku_name="关闭负库存异常",
                initial_inventory=50,
                inbound_quantity=0,
                outbound_quantity=100,
                sales_forecast=300,
                unit_price=100,
                safety_stock_days=15
            ),
            "expected_alert": AlertType.STOCKOUT_RISK,
            "description": "关闭负库存作为异常后，负库存应该计算为缺货风险"
        },
        {
            "name": "关闭零安全库存作为异常",
            "config": AnalysisConfig(sluggish_threshold=1.5, stockout_threshold=0.5, zero_safety_stock_as_anomaly=False),
            "sku_override": SKUData(
                sku_id="CONFIG003",
                sku_name="关闭零安全库存异常",
                initial_inventory=200,
                inbound_quantity=0,
                outbound_quantity=0,
                sales_forecast=300,
                unit_price=100,
                safety_stock_days=0
            ),
            "expected_alert": AlertType.NORMAL,
            "description": "关闭零安全库存作为异常后，安全库存为0时周转比设为1.0（正常范围）"
        },
        {
            "name": "关闭负销售预测作为异常",
            "config": AnalysisConfig(sluggish_threshold=1.5, stockout_threshold=0.5, negative_sales_as_anomaly=False),
            "sku_override": SKUData(
                sku_id="CONFIG004",
                sku_name="关闭负销售预测异常",
                initial_inventory=200,
                inbound_quantity=50,
                outbound_quantity=100,
                sales_forecast=-100,
                unit_price=100,
                safety_stock_days=15
            ),
            "expected_alert": AlertType.SLUGGISH,
            "description": "关闭负销售预测作为异常后，负销售预测导致日均销售为0，应该为呆滞品"
        },
        {
            "name": "默认零销售预测（标记为呆滞品）",
            "config": AnalysisConfig(sluggish_threshold=1.5, stockout_threshold=0.5),
            "sku_override": SKUData(
                sku_id="CONFIG005",
                sku_name="零销售预测商品",
                initial_inventory=200,
                inbound_quantity=0,
                outbound_quantity=0,
                sales_forecast=0,
                unit_price=100,
                safety_stock_days=15
            ),
            "expected_alert": AlertType.SLUGGISH,
            "description": "默认情况下，零销售预测标记为呆滞品（正常业务场景）"
        },
        {
            "name": "开启零销售预测作为异常",
            "config": AnalysisConfig(sluggish_threshold=1.5, stockout_threshold=0.5, zero_sales_as_anomaly=True),
            "sku_override": SKUData(
                sku_id="CONFIG006",
                sku_name="零销售预测作为异常",
                initial_inventory=200,
                inbound_quantity=0,
                outbound_quantity=0,
                sales_forecast=0,
                unit_price=100,
                safety_stock_days=15
            ),
            "expected_alert": AlertType.DATA_ANOMALY,
            "description": "开启zero_sales_as_anomaly后，零销售预测标记为数据异常"
        }
    ]

    for i, case in enumerate(test_cases):
        test_sku = case.get("sku_override", sku)
        analyzer = InventoryAnalyzer(config=case["config"])
        result = analyzer.analyze_sku(test_sku)

        print(f"\n测试用例 {i+1}: {case['name']}")
        print(f"  描述: {case['description']}")
        print(f"  呆滞阈值: {case['config'].sluggish_threshold} 倍")
        print(f"  缺货阈值: {case['config'].stockout_threshold} 倍")
        print(f"  负库存作为异常: {'是' if case['config'].negative_inventory_as_anomaly else '否'}")
        print(f"  零安全库存作为异常: {'是' if case['config'].zero_safety_stock_as_anomaly else '否'}")
        print(f"  负销售预测作为异常: {'是' if case['config'].negative_sales_as_anomaly else '否'}")
        print(f"  零销售预测作为异常: {'是' if case['config'].zero_sales_as_anomaly else '否'}")
        print(f"  周转天数: {result.inventory_turnover_days if result.inventory_turnover_days != float('inf') else '∞'} 天")

        if result.alert_type == case["expected_alert"]:
            print(f"  ✓ 预警类型: {result.alert_type.value} (预期: {case['expected_alert'].value})")
            print(f"  状态: 通过 ✓")
        else:
            print(f"  ✗ 预警类型: {result.alert_type.value} (预期: {case['expected_alert'].value})")
            print(f"  状态: 失败 ✗")
            all_passed = False

    status = "通过 ✓" if all_passed else "失败 ✗"
    print(f"\n测试4结果: {status}")
    return all_passed


def test_summary_statistics():
    print("\n" + "=" * 60)
    print("测试5: 汇总统计功能验证")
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
        ) for i in range(1, 4)
    ]

    test_skus.append(SKUData(
        sku_id="STAT004",
        sku_name="零销售商品",
        initial_inventory=200,
        inbound_quantity=0,
        outbound_quantity=0,
        sales_forecast=0,
        unit_price=100,
        safety_stock_days=15
    ))

    test_skus.append(SKUData(
        sku_id="STAT005",
        sku_name="负库存商品",
        initial_inventory=50,
        inbound_quantity=0,
        outbound_quantity=100,
        sales_forecast=300,
        unit_price=100,
        safety_stock_days=15
    ))

    analyzer = InventoryAnalyzer()
    analysis_list = analyzer.analyze_batch(test_skus)
    summary = analyzer.get_summary_statistics(analysis_list)

    print(f"\n【统计值验证】")
    expected_total_sku = 5
    if summary.total_sku == expected_total_sku:
        print(f"  ✓ 总SKU数量: {summary.total_sku} (预期: {expected_total_sku})")
    else:
        print(f"  ✗ 总SKU数量: {summary.total_sku} (预期: {expected_total_sku})")
        all_passed = False

    expected_infinite_turnover = 1
    if summary.infinite_turnover_count == expected_infinite_turnover:
        print(f"  ✓ 无穷大周转天数: {summary.infinite_turnover_count} (预期: {expected_infinite_turnover})")
    else:
        print(f"  ✗ 无穷大周转天数: {summary.infinite_turnover_count} (预期: {expected_infinite_turnover})")
        all_passed = False

    expected_negative_turnover = 1
    if summary.negative_turnover_count == expected_negative_turnover:
        print(f"  ✓ 负周转天数: {summary.negative_turnover_count} (预期: {expected_negative_turnover})")
    else:
        print(f"  ✗ 负周转天数: {summary.negative_turnover_count} (预期: {expected_negative_turnover})")
        all_passed = False

    expected_negative_inventory = 1
    if summary.negative_inventory_count == expected_negative_inventory:
        print(f"  ✓ 负库存数量: {summary.negative_inventory_count} (预期: {expected_negative_inventory})")
    else:
        print(f"  ✗ 负库存数量: {summary.negative_inventory_count} (预期: {expected_negative_inventory})")
        all_passed = False

    expected_zero_sales = 1
    if summary.zero_sales_count == expected_zero_sales:
        print(f"  ✓ 零销售预测: {summary.zero_sales_count} (预期: {expected_zero_sales})")
    else:
        print(f"  ✗ 零销售预测: {summary.zero_sales_count} (预期: {expected_zero_sales})")
        all_passed = False

    expected_negative_sales = 0
    if summary.negative_sales_count == expected_negative_sales:
        print(f"  ✓ 负销售预测: {summary.negative_sales_count} (预期: {expected_negative_sales})")
    else:
        print(f"  ✗ 负销售预测: {summary.negative_sales_count} (预期: {expected_negative_sales})")
        all_passed = False

    expected_valid_for_avg = 3
    actual_valid_for_avg = summary.total_sku - summary.infinite_turnover_count - summary.negative_turnover_count
    if actual_valid_for_avg == expected_valid_for_avg:
        print(f"  ✓ 有效计算平均值的SKU: {expected_valid_for_avg} 个")
    else:
        print(f"  ✗ 有效计算平均值的SKU: {actual_valid_for_avg} (预期: {expected_valid_for_avg})")
        all_passed = False

    expected_data_anomaly = 1
    if summary.data_anomaly_count == expected_data_anomaly:
        print(f"  ✓ 数据异常数量: {summary.data_anomaly_count} (预期: {expected_data_anomaly})")
    else:
        print(f"  ✗ 数据异常数量: {summary.data_anomaly_count} (预期: {expected_data_anomaly})")
        all_passed = False

    print(f"\n【详细统计输出】")
    print(f"  总SKU数量: {summary.total_sku}")
    print(f"  正常商品: {summary.normal_count} ({summary.normal_count/summary.total_sku*100:.1f}%)")
    print(f"  呆滞商品: {summary.sluggish_count} ({summary.sluggish_ratio*100:.1f}%)")
    print(f"  缺货风险: {summary.stockout_risk_count} ({summary.stockout_risk_ratio*100:.1f}%)")
    print(f"  数据异常: {summary.data_anomaly_count} ({summary.data_anomaly_ratio*100:.1f}%)")
    print(f"  平均周转天数: {summary.avg_turnover_days:.1f} 天")
    total_excluded = summary.infinite_turnover_count + summary.negative_turnover_count
    print(f"    (基于 {summary.total_sku - total_excluded} 个有效SKU计算)")
    if total_excluded > 0:
        print(f"    (⚠ 以下SKU在计算平均值时被排除:)")
        if summary.infinite_turnover_count > 0:
            print(f"      - {summary.infinite_turnover_count} 个因周转天数为无穷大被排除")
        if summary.negative_turnover_count > 0:
            print(f"      - {summary.negative_turnover_count} 个因周转天数为负数被排除")

    status = "通过 ✓" if all_passed else "失败 ✗"
    print(f"\n测试5结果: {status}")
    return all_passed


def test_data_generator():
    print("\n" + "=" * 60)
    print("测试6: 数据生成器验证")
    print("=" * 60)

    all_passed = True

    print(f"\n生成50个SKU进行验证...")
    generator = SKUDataGenerator()
    sku_list = generator.generate_batch(50, include_anomalies=True)

    print(f"\n【数据完整性检查】")
    if len(sku_list) == 50:
        print(f"  ✓ 生成的SKU数量: {len(sku_list)} (预期: 50)")
    else:
        print(f"  ✗ 生成的SKU数量: {len(sku_list)} (预期: 50)")
        all_passed = False

    unique_ids = set()
    valid_prices = True
    has_negative_inventory = False
    has_zero_safety_stock = False
    has_zero_sales = False

    for sku in sku_list:
        if sku.sku_id in unique_ids:
            print(f"  ✗ 发现重复的SKU ID: {sku.sku_id}")
            all_passed = False
        unique_ids.add(sku.sku_id)

        if sku.unit_price <= 0:
            print(f"  ✗ SKU {sku.sku_id} 的单价无效: {sku.unit_price}")
            valid_prices = False

        ending_inventory = sku.initial_inventory + sku.inbound_quantity - sku.outbound_quantity
        if ending_inventory < 0:
            has_negative_inventory = True

        if sku.safety_stock_days <= 0:
            has_zero_safety_stock = True

        if sku.sales_forecast <= 0:
            has_zero_sales = True

    if valid_prices:
        print(f"  ✓ 所有SKU的单价均为正数")
    else:
        all_passed = False

    if has_negative_inventory:
        print(f"  ✓ 包含负库存数据（真实场景）")
    else:
        print(f"  ⚠ 未包含负库存数据")

    if has_zero_safety_stock:
        print(f"  ✓ 包含零/负安全库存数据")
    else:
        print(f"  ⚠ 未包含零/负安全库存数据")

    if has_zero_sales:
        print(f"  ✓ 包含零/负销售预测数据")
    else:
        print(f"  ⚠ 未包含零/负销售预测数据")

    print(f"\n【场景覆盖验证】")
    analyzer = InventoryAnalyzer()
    analysis_list = analyzer.analyze_batch(sku_list)
    summary = analyzer.get_summary_statistics(analysis_list)

    print(f"  正常商品: {summary.normal_count} 个 ({summary.normal_ratio*100:.1f}%)")
    print(f"  呆滞商品: {summary.sluggish_count} 个 ({summary.sluggish_ratio*100:.1f}%)")
    print(f"  缺货风险: {summary.stockout_risk_count} 个 ({summary.stockout_risk_ratio*100:.1f}%)")
    print(f"  数据异常: {summary.data_anomaly_count} 个 ({summary.data_anomaly_ratio*100:.1f}%)")
    print(f"  无穷大周转天数: {summary.infinite_turnover_count} 个")
    print(f"  负库存数量: {summary.negative_inventory_count} 个")

    if summary.sluggish_count >= 5:
        print(f"  ✓ 呆滞品场景覆盖良好")
    else:
        print(f"  ⚠ 呆滞品数量较少: {summary.sluggish_count} 个")

    if summary.stockout_risk_count >= 3:
        print(f"  ✓ 缺货风险场景覆盖良好")
    else:
        print(f"  ⚠ 缺货风险数量较少: {summary.stockout_risk_count} 个")

    if summary.data_anomaly_count > 0:
        print(f"  ✓ 数据异常场景覆盖")
    else:
        print(f"  ⚠ 未生成数据异常场景")

    if summary.infinite_turnover_count > 0:
        print(f"  ✓ 无穷大周转天数场景覆盖")
    else:
        print(f"  ⚠ 未生成无穷大周转天数场景")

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
    print(f"\n测试6结果: {status}")
    return all_passed


def run_all_tests():
    print("\n" + "=" * 60)
    print("库存预警工具 - 完整验证测试")
    print("=" * 60)

    results = []

    results.append(("库存周转天数计算", test_inventory_turnover_calculation()))
    results.append(("预警类型判断逻辑", test_alert_type_detection()))
    results.append(("数据异常检测", test_data_anomaly_detection()))
    results.append(("可配置阈值", test_configurable_thresholds()))
    results.append(("汇总统计功能", test_summary_statistics()))
    results.append(("数据生成器", test_data_generator()))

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
