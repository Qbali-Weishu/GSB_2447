from dataclasses import dataclass
from typing import List, Dict
import math
from enum import Enum


class AlertType(Enum):
    NORMAL = "normal"
    SLUGGISH = "sluggish"
    STOCKOUT_RISK = "stockout_risk"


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


class InventoryAnalyzer:
    def __init__(self):
        self.sluggish_threshold = 1.5
        self.stockout_threshold = 0.5

    def analyze_sku(self, sku_data: SKUData) -> SKUAnalysis:
        ending_inventory = (
            sku_data.initial_inventory
            + sku_data.inbound_quantity
            - sku_data.outbound_quantity
        )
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

        alert_type, risk_score = self._determine_alert_type(
            inventory_turnover_days,
            sku_data.safety_stock_days,
            daily_sales,
            inventory_amount
        )

        return SKUAnalysis(
            sku_data=sku_data,
            ending_inventory=ending_inventory,
            inventory_amount=inventory_amount,
            daily_sales=daily_sales,
            inventory_turnover_days=inventory_turnover_days,
            alert_type=alert_type,
            risk_score=risk_score
        )

    def analyze_batch(self, sku_data_list: List[SKUData]) -> List[SKUAnalysis]:
        return [self.analyze_sku(sku) for sku in sku_data_list]

    def _determine_alert_type(
        self,
        turnover_days: float,
        safety_stock_days: float,
        daily_sales: float,
        inventory_amount: float
    ) -> tuple:
        if turnover_days == float('inf') or daily_sales <= 0:
            return AlertType.SLUGGISH, 1.0

        turnover_ratio = turnover_days / safety_stock_days

        if turnover_ratio >= self.sluggish_threshold:
            risk_score = min(1.0, (turnover_ratio - self.sluggish_threshold) / 3.0)
            return AlertType.SLUGGISH, risk_score
        elif turnover_ratio <= self.stockout_threshold:
            risk_score = min(1.0, (self.stockout_threshold - turnover_ratio) / self.stockout_threshold)
            return AlertType.STOCKOUT_RISK, risk_score
        else:
            risk_score = 0.0
            return AlertType.NORMAL, risk_score

    def get_summary_statistics(self, analysis_list: List[SKUAnalysis]) -> Dict:
        total_sku = len(analysis_list)
        sluggish_count = sum(1 for a in analysis_list if a.alert_type == AlertType.SLUGGISH)
        stockout_risk_count = sum(1 for a in analysis_list if a.alert_type == AlertType.STOCKOUT_RISK)
        normal_count = total_sku - sluggish_count - stockout_risk_count

        total_inventory = sum(a.ending_inventory for a in analysis_list)
        total_inventory_amount = sum(a.inventory_amount for a in analysis_list)
        total_daily_sales = sum(a.daily_sales for a in analysis_list)

        valid_turnover = [a.inventory_turnover_days for a in analysis_list if a.inventory_turnover_days != float('inf')]
        avg_turnover_days = sum(valid_turnover) / len(valid_turnover) if valid_turnover else 0

        return {
            'total_sku': total_sku,
            'sluggish_count': sluggish_count,
            'stockout_risk_count': stockout_risk_count,
            'normal_count': normal_count,
            'total_inventory': total_inventory,
            'total_inventory_amount': total_inventory_amount,
            'total_daily_sales': total_daily_sales,
            'avg_turnover_days': avg_turnover_days,
            'sluggish_ratio': sluggish_count / total_sku if total_sku > 0 else 0,
            'stockout_risk_ratio': stockout_risk_count / total_sku if total_sku > 0 else 0
        }
