import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from typing import List, Optional, Tuple
import numpy as np
from core import SKUAnalysis, AlertType


class InventoryVisualizer:
    def __init__(self):
        plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False
        self.colors = {
            AlertType.NORMAL: '#4CAF50',
            AlertType.SLUGGISH: '#F44336',
            AlertType.STOCKOUT_RISK: '#FF9800',
            AlertType.DATA_ANOMALY: '#9C27B0'
        }
        self.labels = {
            AlertType.NORMAL: '正常商品',
            AlertType.SLUGGISH: '呆滞品 (高库存低周转)',
            AlertType.STOCKOUT_RISK: '缺货风险品 (低库存高销量)',
            AlertType.DATA_ANOMALY: '数据异常'
        }
        self.infinite_fixed_position = 999

    def _normalize_bubble_size(self, values: List[float], min_size: float = 50, max_size: float = 2000) -> List[float]:
        if not values:
            return []

        min_val = min(values)
        max_val = max(values)

        if max_val == min_val:
            return [(min_size + max_size) / 2 for _ in values]

        normalized = []
        for val in values:
            size = min_size + (max_size - min_size) * (val - min_val) / (max_val - min_val)
            normalized.append(size)

        return normalized

    def _separate_infinite_items(
        self,
        analysis_list: List[SKUAnalysis]
    ) -> Tuple[List[SKUAnalysis], List[SKUAnalysis]]:
        finite_items = []
        infinite_items = []

        for analysis in analysis_list:
            if analysis.inventory_turnover_days == float('inf'):
                infinite_items.append(analysis)
            else:
                finite_items.append(analysis)

        return finite_items, infinite_items

    def create_bubble_chart(
        self,
        analysis_list: List[SKUAnalysis],
        title: str = '库存周转天数与日均销量分析',
        save_path: Optional[str] = None,
        show: bool = True,
        show_infinite_items: bool = True
    ):
        fig, ax = plt.subplots(figsize=(14, 10), dpi=100)

        finite_items, infinite_items = self._separate_infinite_items(analysis_list)

        normal_x, normal_y, normal_size, normal_labels = [], [], [], []
        sluggish_x, sluggish_y, sluggish_size, sluggish_labels = [], [], [], []
        stockout_x, stockout_y, stockout_size, stockout_labels = [], [], [], []
        anomaly_x, anomaly_y, anomaly_size, anomaly_labels = [], [], [], []

        max_turnover_display = 0
        max_daily_sales = 0

        for analysis in finite_items:
            turnover_days = analysis.inventory_turnover_days
            daily_sales = analysis.daily_sales
            inventory_amount = analysis.inventory_amount

            if turnover_days < 0 and turnover_days != float('-inf'):
                display_x = 0
            elif turnover_days == float('-inf'):
                display_x = 0
            else:
                display_x = turnover_days

            if turnover_days != float('-inf') and turnover_days != float('inf') and turnover_days > 0:
                max_turnover_display = max(max_turnover_display, turnover_days)
            max_daily_sales = max(max_daily_sales, daily_sales)

            if analysis.alert_type == AlertType.NORMAL:
                normal_x.append(display_x)
                normal_y.append(daily_sales)
                normal_size.append(inventory_amount)
                normal_labels.append(analysis.sku_data.sku_id)
            elif analysis.alert_type == AlertType.SLUGGISH:
                sluggish_x.append(display_x)
                sluggish_y.append(daily_sales)
                sluggish_size.append(inventory_amount)
                sluggish_labels.append(analysis.sku_data.sku_id)
            elif analysis.alert_type == AlertType.STOCKOUT_RISK:
                stockout_x.append(display_x)
                stockout_y.append(daily_sales)
                stockout_size.append(inventory_amount)
                stockout_labels.append(analysis.sku_data.sku_id)
            elif analysis.alert_type == AlertType.DATA_ANOMALY:
                anomaly_x.append(display_x)
                anomaly_y.append(daily_sales)
                anomaly_size.append(inventory_amount)
                anomaly_labels.append(analysis.sku_data.sku_id)

        if show_infinite_items and infinite_items:
            if max_turnover_display == 0:
                infinite_x = self.infinite_fixed_position
            else:
                infinite_x = max(max_turnover_display * 1.2, self.infinite_fixed_position)

            for analysis in infinite_items:
                daily_sales = analysis.daily_sales
                inventory_amount = analysis.inventory_amount
                max_daily_sales = max(max_daily_sales, daily_sales)

                if analysis.alert_type == AlertType.NORMAL:
                    normal_x.append(infinite_x)
                    normal_y.append(daily_sales)
                    normal_size.append(inventory_amount)
                    normal_labels.append(analysis.sku_data.sku_id)
                elif analysis.alert_type == AlertType.SLUGGISH:
                    sluggish_x.append(infinite_x)
                    sluggish_y.append(daily_sales)
                    sluggish_size.append(inventory_amount)
                    sluggish_labels.append(analysis.sku_data.sku_id)
                elif analysis.alert_type == AlertType.STOCKOUT_RISK:
                    stockout_x.append(infinite_x)
                    stockout_y.append(daily_sales)
                    stockout_size.append(inventory_amount)
                    stockout_labels.append(analysis.sku_data.sku_id)
                elif analysis.alert_type == AlertType.DATA_ANOMALY:
                    anomaly_x.append(infinite_x)
                    anomaly_y.append(daily_sales)
                    anomaly_size.append(inventory_amount)
                    anomaly_labels.append(analysis.sku_data.sku_id)

        all_sizes = (
            normal_size + sluggish_size + stockout_size + anomaly_size
        )
        normalized_sizes = self._normalize_bubble_size(all_sizes)

        idx = 0
        normal_sizes = normalized_sizes[idx:idx + len(normal_size)]
        idx += len(normal_size)
        sluggish_sizes = normalized_sizes[idx:idx + len(sluggish_size)]
        idx += len(sluggish_size)
        stockout_sizes = normalized_sizes[idx:idx + len(stockout_size)]
        idx += len(stockout_size)
        anomaly_sizes = normalized_sizes[idx:idx + len(anomaly_size)]

        scatter_normal = ax.scatter(
            normal_x, normal_y,
            s=normal_sizes,
            c=self.colors[AlertType.NORMAL],
            alpha=0.6,
            edgecolors='darkgreen',
            linewidth=1.5,
            zorder=2
        )

        scatter_sluggish = ax.scatter(
            sluggish_x, sluggish_y,
            s=sluggish_sizes,
            c=self.colors[AlertType.SLUGGISH],
            alpha=0.7,
            edgecolors='darkred',
            linewidth=1.5,
            zorder=3
        )

        scatter_stockout = ax.scatter(
            stockout_x, stockout_y,
            s=stockout_sizes,
            c=self.colors[AlertType.STOCKOUT_RISK],
            alpha=0.7,
            edgecolors='darkorange',
            linewidth=1.5,
            zorder=3
        )

        scatter_anomaly = None
        if anomaly_x:
            scatter_anomaly = ax.scatter(
                anomaly_x, anomaly_y,
                s=anomaly_sizes,
                c=self.colors[AlertType.DATA_ANOMALY],
                alpha=0.7,
                edgecolors='purple',
                linewidth=1.5,
                zorder=4,
                marker='X'
            )

        for i, (x, y) in enumerate(zip(sluggish_x, sluggish_y)):
            ax.annotate(
                sluggish_labels[i],
                (x, y),
                xytext=(10, 10),
                textcoords='offset points',
                fontsize=9,
                fontweight='bold',
                color='darkred',
                zorder=4,
                arrowprops=dict(arrowstyle='->', color='darkred', alpha=0.6)
            )

        for i, (x, y) in enumerate(zip(stockout_x, stockout_y)):
            ax.annotate(
                stockout_labels[i],
                (x, y),
                xytext=(10, 10),
                textcoords='offset points',
                fontsize=9,
                fontweight='bold',
                color='darkorange',
                zorder=4,
                arrowprops=dict(arrowstyle='->', color='darkorange', alpha=0.6)
            )

        for i, (x, y) in enumerate(zip(anomaly_x, anomaly_y)):
            ax.annotate(
                anomaly_labels[i],
                (x, y),
                xytext=(10, 10),
                textcoords='offset points',
                fontsize=9,
                fontweight='bold',
                color='purple',
                zorder=4,
                arrowprops=dict(arrowstyle='->', color='purple', alpha=0.6)
            )

        ax.set_xlabel('库存周转天数 (天)', fontsize=12, fontweight='bold')
        ax.set_ylabel('日均销量 (件/天)', fontsize=12, fontweight='bold')
        ax.set_title(title, fontsize=16, fontweight='bold', pad=20)

        ax.grid(True, linestyle='--', alpha=0.5, zorder=1)

        legend_elements = [
            mpatches.Patch(
                color=self.colors[AlertType.SLUGGISH],
                label=f"{self.labels[AlertType.SLUGGISH]} ({len(sluggish_x)}个)"
            ),
            mpatches.Patch(
                color=self.colors[AlertType.STOCKOUT_RISK],
                label=f"{self.labels[AlertType.STOCKOUT_RISK]} ({len(stockout_x)}个)"
            ),
            mpatches.Patch(
                color=self.colors[AlertType.NORMAL],
                label=f"{self.labels[AlertType.NORMAL]} ({len(normal_x)}个)"
            )
        ]

        if anomaly_x:
            legend_elements.append(
                mpatches.Patch(
                    color=self.colors[AlertType.DATA_ANOMALY],
                    label=f"{self.labels[AlertType.DATA_ANOMALY]} ({len(anomaly_x)}个)"
                )
            )

        ax.legend(
            handles=legend_elements,
            loc='upper right',
            fontsize=10,
            title='预警类型',
            title_fontsize=11
        )

        if show_infinite_items and infinite_items:
            if max_turnover_display == 0:
                infinite_x = self.infinite_fixed_position
            else:
                infinite_x = max(max_turnover_display * 1.2, self.infinite_fixed_position)

            ax.axvline(x=infinite_x, color='gray', linestyle='--', alpha=0.5, zorder=1)
            ax.text(
                infinite_x, ax.get_ylim()[1] * 1.02 if ax.get_ylim()[1] > 0 else 10,
                f'{infinite_x:.0f} (无穷大周转天数)',
                ha='center', va='bottom',
                fontsize=10, color='gray',
                transform=ax.get_xaxis_transform()
            )

            xticks = ax.get_xticks().tolist()
            xtick_labels = [f'{int(t)}' for t in xticks]
            ax.set_xticks(xticks + [infinite_x])
            ax.set_xticklabels(xtick_labels + [f'{int(infinite_x)}'])

        bubble_sizes = [50, 500, 1000, 2000]
        bubble_labels = ['小', '中', '大', '超大']

        scatter_legend = ax.legend(
            handles=[
                plt.scatter([], [], s=size, c='gray', alpha=0.5, edgecolors='darkgray')
                for size in bubble_sizes
            ],
            labels=bubble_labels,
            loc='lower right',
            title='库存金额大小',
            title_fontsize=10,
            fontsize=9
        )
        ax.add_artist(ax.get_legend())

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"图表已保存到: {save_path}")

        if show:
            plt.show()

        plt.close()

    def create_summary_chart(
        self,
        analysis_list: List[SKUAnalysis],
        save_path: Optional[str] = None,
        show: bool = True
    ):
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        fig.suptitle('库存预警分析汇总', fontsize=16, fontweight='bold')

        alert_counts = {
            AlertType.NORMAL: 0,
            AlertType.SLUGGISH: 0,
            AlertType.STOCKOUT_RISK: 0,
            AlertType.DATA_ANOMALY: 0
        }

        for analysis in analysis_list:
            alert_counts[analysis.alert_type] += 1

        finite_items, infinite_items = self._separate_infinite_items(analysis_list)
        negative_inventory_count = sum(1 for a in analysis_list if a.ending_inventory < 0)
        zero_sales_count = sum(1 for a in analysis_list if a.sku_data.sales_forecast <= 0)

        labels = [self.labels[k] for k in alert_counts.keys() if alert_counts[k] > 0]
        values = [v for v in alert_counts.values() if v > 0]
        colors = [self.colors[k] for k, v in alert_counts.items() if v > 0]

        ax1 = axes[0, 0]
        if values:
            wedges, texts, autotexts = ax1.pie(
                values,
                labels=labels,
                colors=colors,
                autopct='%1.1f%%',
                startangle=90,
                textprops={'fontsize': 9}
            )
        ax1.set_title('SKU预警类型分布', fontsize=12, fontweight='bold')

        ax2 = axes[0, 1]
        categories = ['呆滞品', '缺货风险', '数据异常', '正常']
        avg_turnover = []

        for alert_type in [AlertType.SLUGGISH, AlertType.STOCKOUT_RISK, AlertType.DATA_ANOMALY, AlertType.NORMAL]:
            items = [
                a for a in analysis_list
                if a.alert_type == alert_type
                and a.inventory_turnover_days != float('inf')
                and a.inventory_turnover_days != float('-inf')
            ]
            if items:
                avg = sum(a.inventory_turnover_days for a in items) / len(items)
            else:
                avg = 0
            avg_turnover.append(avg)

        bar_colors = [
            self.colors[AlertType.SLUGGISH],
            self.colors[AlertType.STOCKOUT_RISK],
            self.colors[AlertType.DATA_ANOMALY],
            self.colors[AlertType.NORMAL]
        ]
        bars = ax2.bar(categories, avg_turnover, color=bar_colors, alpha=0.7, edgecolor='darkgray')
        ax2.set_ylabel('平均周转天数 (天)', fontsize=10)
        ax2.set_title('各类型平均周转天数', fontsize=12, fontweight='bold')
        ax2.grid(axis='y', alpha=0.3)

        for bar in bars:
            height = bar.get_height()
            if height > 0:
                ax2.text(bar.get_x() + bar.get_width() / 2., height,
                         f'{height:.1f}',
                         ha='center', va='bottom', fontsize=9)

        ax3 = axes[1, 0]
        inventory_amounts = {
            AlertType.NORMAL: 0,
            AlertType.SLUGGISH: 0,
            AlertType.STOCKOUT_RISK: 0,
            AlertType.DATA_ANOMALY: 0
        }

        for analysis in analysis_list:
            inventory_amounts[analysis.alert_type] += analysis.inventory_amount

        amounts = [
            inventory_amounts[AlertType.SLUGGISH] / 10000,
            inventory_amounts[AlertType.STOCKOUT_RISK] / 10000,
            inventory_amounts[AlertType.DATA_ANOMALY] / 10000,
            inventory_amounts[AlertType.NORMAL] / 10000
        ]

        bars2 = ax3.bar(categories, amounts, color=bar_colors, alpha=0.7, edgecolor='darkgray')
        ax3.set_ylabel('库存金额 (万元)', fontsize=10)
        ax3.set_title('各类型库存金额', fontsize=12, fontweight='bold')
        ax3.grid(axis='y', alpha=0.3)

        for bar in bars2:
            height = bar.get_height()
            if height != 0:
                ax3.text(bar.get_x() + bar.get_width() / 2., height + (max(amounts) * 0.02 if max(amounts) > 0 else 0.1),
                         f'{height:.2f}万',
                         ha='center', va='bottom', fontsize=9)

        ax4 = axes[1, 1]
        ax4.axis('off')

        from core import InventoryAnalyzer
        analyzer = InventoryAnalyzer()
        summary = analyzer.get_summary_statistics(analysis_list)

        total_valid_for_avg = len(analysis_list) - summary.infinite_turnover_count

        summary_text = f"""
库存预警分析报告
{'='*50}

【基本统计】
总SKU数量: {summary.total_sku}
正常商品: {summary.normal_count} ({summary.normal_count/summary.total_sku*100:.1f}%)
呆滞商品: {summary.sluggish_count} ({summary.sluggish_ratio*100:.1f}%)
缺货风险: {summary.stockout_risk_count} ({summary.stockout_risk_ratio*100:.1f}%)
数据异常: {summary.data_anomaly_count} ({summary.data_anomaly_ratio*100:.1f}%)

【特殊情况统计】
无穷大周转天数: {summary.infinite_turnover_count} 个 (计算平均值时已排除)
负库存数量: {summary.negative_inventory_count} 个
零销售预测: {summary.zero_sales_count} 个
零安全库存: {summary.zero_safety_stock_count} 个

【库存统计】
总库存量: {summary.total_inventory:,.0f} 件
总库存金额: {summary.total_inventory_amount:,.0f} 元
总日均销量: {summary.total_daily_sales:,.1f} 件/天
平均周转天数: {summary.avg_turnover_days:.1f} 天
  (基于 {total_valid_for_avg} 个有效SKU计算，{summary.infinite_turnover_count} 个因无穷大被排除)

{'='*50}
【高风险预警】
- 呆滞商品占用资金: {inventory_amounts[AlertType.SLUGGISH]:,.0f} 元
- 数据异常需关注: {summary.data_anomaly_count} 个SKU
- 缺货风险商品: {summary.stockout_risk_count} 个
        """

        ax4.text(0.02, 0.98, summary_text, transform=ax4.transAxes,
                 fontsize=9, verticalalignment='top',
                 bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

        plt.tight_layout()

        if save_path:
            summary_save_path = save_path.replace('.png', '_summary.png') if save_path else None
            if summary_save_path:
                plt.savefig(summary_save_path, dpi=150, bbox_inches='tight')
                print(f"汇总图表已保存到: {summary_save_path}")

        if show:
            plt.show()

        plt.close()
