from dataclasses import dataclass, field
from typing import List, Dict, Optional
import math
from enum import Enum


class AlertType(Enum):
    NORMAL = "normal"
    SLUGGISH = "sluggish"
    STOCKOUT_RISK = "stockout_risk"
    DATA_ANOMALY = "data_anomaly"


@dataclass
class SKUData:
    sku_id: str
    sku_name: str
    initial_inventory: float
    inbound_quantity: float
    outbound_quantity: float
    sales_forecast: float
    unit_price: float
    safety_stock_days: float


@dataclass
class SKUAnalysis:
    sku_data: SKUData
    ending_inventory: float
    inventory_amount: float
    daily_sales: float
    inventory_turnover_days: float
    alert_type: AlertType
    risk_score: float
    anomaly_reason: str = ""


@dataclass
class AnalysisConfig:
    sluggish_threshold: float = 1.5
    stockout_threshold: float = 0.5
    negative_inventory_as_anomaly: bool = True
    zero_safety_stock_as_anomaly: bool = True
    negative_sales_as_anomaly: bool = True
    zero_sales_as_anomaly: bool = False


@dataclass
class SummaryStatistics:
    total_sku: int = 0
    normal_count: int = 0
    sluggish_count: int = 0
    stockout_risk_count: int = 0
    data_anomaly_count: int = 0
    infinite_turnover_count: int = 0
    negative_turnover_count: int = 0
    negative_inventory_count: int = 0
    zero_sales_count: int = 0
    negative_sales_count: int = 0
    zero_safety_stock_count: int = 0
    total_inventory: float = 0.0
    total_inventory_amount: float = 0.0
    total_daily_sales: float = 0.0
    avg_turnover_days: float = 0.0
    normal_ratio: float = 0.0
    sluggish_ratio: float = 0.0
    stockout_risk_ratio: float = 0.0
    data_anomaly_ratio: float = 0.0

    def to_dict(self) -> Dict:
        return {
            'total_sku': self.total_sku,
            'normal_count': self.normal_count,
            'sluggish_count': self.sluggish_count,
            'stockout_risk_count': self.stockout_risk_count,
            'data_anomaly_count': self.data_anomaly_count,
            'infinite_turnover_count': self.infinite_turnover_count,
            'negative_turnover_count': self.negative_turnover_count,
            'negative_inventory_count': self.negative_inventory_count,
            'zero_sales_count': self.zero_sales_count,
            'negative_sales_count': self.negative_sales_count,
            'zero_safety_stock_count': self.zero_safety_stock_count,
            'total_inventory': self.total_inventory,
            'total_inventory_amount': self.total_inventory_amount,
            'total_daily_sales': self.total_daily_sales,
            'avg_turnover_days': self.avg_turnover_days,
            'normal_ratio': self.normal_ratio,
            'sluggish_ratio': self.sluggish_ratio,
            'stockout_risk_ratio': self.stockout_risk_ratio,
            'data_anomaly_ratio': self.data_anomaly_ratio
        }


class InventoryAnalyzer:
    def __init__(self, config: Optional[AnalysisConfig] = None):
        self.config = config or AnalysisConfig()

    def analyze_sku(self, sku_data: SKUData) -> SKUAnalysis:
        ending_inventory = (
            sku_data.initial_inventory
            + sku_data.inbound_quantity
            - sku_data.outbound_quantity
        )

        if sku_data.unit_price < 0:
            inventory_amount = 0.0
        else:
            inventory_amount = ending_inventory * sku_data.unit_price

        if sku_data.sales_forecast <= 0:
            daily_sales = 0.0
            inventory_turnover_days = float('inf')
        else:
            daily_sales = sku_data.sales_forecast / 30
            if daily_sales <= 0:
                inventory_turnover_days = float('inf')
            else:
                inventory_turnover_days = ending_inventory / daily_sales

        alert_type, risk_score, anomaly_reason = self._determine_alert_type(
            inventory_turnover_days,
            sku_data.safety_stock_days,
            daily_sales,
            inventory_amount,
            ending_inventory,
            sku_data
        )

        return SKUAnalysis(
            sku_data=sku_data,
            ending_inventory=ending_inventory,
            inventory_amount=inventory_amount,
            daily_sales=daily_sales,
            inventory_turnover_days=inventory_turnover_days,
            alert_type=alert_type,
            risk_score=risk_score,
            anomaly_reason=anomaly_reason
        )

    def analyze_batch(self, sku_data_list: List[SKUData]) -> List[SKUAnalysis]:
        return [self.analyze_sku(sku) for sku in sku_data_list]

    def _determine_alert_type(
        self,
        turnover_days: float,
        safety_stock_days: float,
        daily_sales: float,
        inventory_amount: float,
        ending_inventory: float,
        sku_data: SKUData
    ) -> tuple:
        anomaly_reasons = []

        if self.config.negative_inventory_as_anomaly and ending_inventory < 0:
            anomaly_reasons.append(f"期末库存为负 ({ending_inventory:.0f}件)")

        if self.config.zero_safety_stock_as_anomaly and safety_stock_days <= 0:
            anomaly_reasons.append(f"安全库存天数异常 ({safety_stock_days:.0f}天)")

        if self.config.negative_sales_as_anomaly and sku_data.sales_forecast < 0:
            anomaly_reasons.append(f"销售预测为负 ({sku_data.sales_forecast:.0f}件)")

        if self.config.zero_sales_as_anomaly and sku_data.sales_forecast == 0:
            anomaly_reasons.append("销售预测为零")

        if anomaly_reasons:
            return AlertType.DATA_ANOMALY, 1.0, "; ".join(anomaly_reasons)

        if turnover_days == float('inf') or daily_sales <= 0:
            return AlertType.SLUGGISH, 1.0, "销售预测为零"

        if safety_stock_days <= 0:
            turnover_ratio = 1.0
        else:
            turnover_ratio = turnover_days / safety_stock_days

        if turnover_ratio >= self.config.sluggish_threshold:
            risk_score = min(1.0, (turnover_ratio - self.config.sluggish_threshold) / 3.0)
            return AlertType.SLUGGISH, risk_score, ""
        elif turnover_ratio <= self.config.stockout_threshold:
            risk_score = min(1.0, (self.config.stockout_threshold - turnover_ratio) / self.config.stockout_threshold)
            return AlertType.STOCKOUT_RISK, risk_score, ""
        else:
            return AlertType.NORMAL, 0.0, ""

    def get_summary_statistics(self, analysis_list: List[SKUAnalysis]) -> SummaryStatistics:
        stats = SummaryStatistics()

        stats.total_sku = len(analysis_list)

        stats.normal_count = sum(1 for a in analysis_list if a.alert_type == AlertType.NORMAL)
        stats.sluggish_count = sum(1 for a in analysis_list if a.alert_type == AlertType.SLUGGISH)
        stats.stockout_risk_count = sum(1 for a in analysis_list if a.alert_type == AlertType.STOCKOUT_RISK)
        stats.data_anomaly_count = sum(1 for a in analysis_list if a.alert_type == AlertType.DATA_ANOMALY)

        stats.infinite_turnover_count = sum(1 for a in analysis_list if a.inventory_turnover_days == float('inf'))
        stats.negative_turnover_count = sum(
            1 for a in analysis_list
            if a.inventory_turnover_days != float('inf')
            and a.inventory_turnover_days != float('-inf')
            and a.inventory_turnover_days < 0
        )
        stats.negative_inventory_count = sum(1 for a in analysis_list if a.ending_inventory < 0)
        stats.zero_sales_count = sum(1 for a in analysis_list if a.sku_data.sales_forecast == 0)
        stats.negative_sales_count = sum(1 for a in analysis_list if a.sku_data.sales_forecast < 0)
        stats.zero_safety_stock_count = sum(1 for a in analysis_list if a.sku_data.safety_stock_days <= 0)

        stats.total_inventory = sum(a.ending_inventory for a in analysis_list)
        stats.total_inventory_amount = sum(a.inventory_amount for a in analysis_list)
        stats.total_daily_sales = sum(a.daily_sales for a in analysis_list)

        valid_turnover = [
            a.inventory_turnover_days
            for a in analysis_list
            if a.inventory_turnover_days != float('inf')
            and a.inventory_turnover_days != float('-inf')
            and a.inventory_turnover_days >= 0
        ]

        if valid_turnover:
            stats.avg_turnover_days = sum(valid_turnover) / len(valid_turnover)
        else:
            stats.avg_turnover_days = 0.0

        if stats.total_sku > 0:
            stats.normal_ratio = stats.normal_count / stats.total_sku
            stats.sluggish_ratio = stats.sluggish_count / stats.total_sku
            stats.stockout_risk_ratio = stats.stockout_risk_count / stats.total_sku
            stats.data_anomaly_ratio = stats.data_anomaly_count / stats.total_sku

        return stats

    def get_anomaly_details(self, analysis_list: List[SKUAnalysis]) -> List[SKUAnalysis]:
        return [a for a in analysis_list if a.alert_type == AlertType.DATA_ANOMALY]

    def get_infinite_turnover_list(self, analysis_list: List[SKUAnalysis]) -> List[SKUAnalysis]:
        return [a for a in analysis_list if a.inventory_turnover_days == float('inf')]
