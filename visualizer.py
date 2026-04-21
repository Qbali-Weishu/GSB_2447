import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from typing import List, Optional
import numpy as np
from core import SKUAnalysis, AlertType


class InventoryVisualizer:
    def __init__(self):
        plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False
        self.colors = {
            AlertType.NORMAL: '#4CAF50',
            AlertType.SLUGGISH: '#F44336',
            AlertType.STOCKOUT_RISK: '#FF9800'
        }
        self.labels = {
            AlertType.NORMAL: '正常商品',
            AlertType.SLUGGISH: '呆滞品 (高库存低周转)',
            AlertType.STOCKOUT_RISK: '缺货风险品 (低库存高销量)'
        }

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

    def create_bubble_chart(
        self,
        analysis_list: List[SKUAnalysis],
        title: str = '库存周转天数与日均销量分析',
        save_path: Optional[str] = None,
        show: bool = True
    ):
        fig, ax = plt.subplots(figsize=(14, 10), dpi=100)

        normal_x, normal_y, normal_size, normal_labels = [], [], [], []
        sluggish_x, sluggish_y, sluggish_size, sluggish_labels = [], [], [], []
        stockout_x, stockout_y, stockout_size, stockout_labels = [], [], [], []

        max_turnover_display = 0
        max_daily_sales = 0

        for analysis in analysis_list:
            turnover_days = analysis.inventory_turnover_days
            if turnover_days == float('inf'):
                turnover_days = 365

            daily_sales = analysis.daily_sales
            inventory_amount = analysis.inventory_amount

            max_turnover_display = max(max_turnover_display, turnover_days)
            max_daily_sales = max(max_daily_sales, daily_sales)

            if analysis.alert_type == AlertType.NORMAL:
                normal_x.append(turnover_days)
                normal_y.append(daily_sales)
                normal_size.append(inventory_amount)
                normal_labels.append(analysis.sku_data.sku_id)
            elif analysis.alert_type == AlertType.SLUGGISH:
                sluggish_x.append(turnover_days)
                sluggish_y.append(daily_sales)
                sluggish_size.append(inventory_amount)
                sluggish_labels.append(analysis.sku_data.sku_id)
            elif analysis.alert_type == AlertType.STOCKOUT_RISK:
                stockout_x.append(turnover_days)
                stockout_y.append(daily_sales)
                stockout_size.append(inventory_amount)
                stockout_labels.append(analysis.sku_data.sku_id)

        all_sizes = normal_size + sluggish_size + stockout_size
        normalized_sizes = self._normalize_bubble_size(all_sizes)

        idx = 0
        normal_sizes = normalized_sizes[idx:idx + len(normal_size)]
        idx += len(normal_size)
        sluggish_sizes = normalized_sizes[idx:idx + len(sluggish_size)]
        idx += len(sluggish_size)
        stockout_sizes = normalized_sizes[idx:idx + len(stockout_size)]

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

        ax.legend(
            handles=legend_elements,
            loc='upper right',
            fontsize=10,
            title='预警类型',
            title_fontsize=11
        )

        min_amount = min(all_sizes) if all_sizes else 0
        max_amount = max(all_sizes) if all_sizes else 1

        bubble_sizes = [50, 500, 1000, 2000]
        bubble_labels = ['小', '中', '大', '超大']

        for i, (size, label) in enumerate(zip(bubble_sizes, bubble_labels)):
            ax.scatter(
                [], [],
                s=size,
                c='gray',
                alpha=0.5,
                edgecolors='darkgray',
                linewidth=1
            )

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
        ax.add_artist(legend_elements[0].get_figure().get_axes()[0].get_legend() if legend_elements else ax.get_legend())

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
            AlertType.STOCKOUT_RISK: 0
        }

        for analysis in analysis_list:
            alert_counts[analysis.alert_type] += 1

        labels = [self.labels[k] for k in alert_counts.keys()]
        values = list(alert_counts.values())
        colors = [self.colors[k] for k in alert_counts.keys()]

        ax1 = axes[0, 0]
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
        categories = ['呆滞品', '缺货风险', '正常']
        avg_turnover = []

        for alert_type in [AlertType.SLUGGISH, AlertType.STOCKOUT_RISK, AlertType.NORMAL]:
            items = [a for a in analysis_list if a.alert_type == alert_type and a.inventory_turnover_days != float('inf')]
            if items:
                avg = sum(a.inventory_turnover_days for a in items) / len(items)
            else:
                avg = 0
            avg_turnover.append(avg)

        bar_colors = [self.colors[AlertType.SLUGGISH], self.colors[AlertType.STOCKOUT_RISK], self.colors[AlertType.NORMAL]]
        ax2.bar(categories, avg_turnover, color=bar_colors, alpha=0.7, edgecolor='darkgray')
        ax2.set_ylabel('平均周转天数 (天)', fontsize=10)
        ax2.set_title('各类型平均周转天数', fontsize=12, fontweight='bold')
        ax2.grid(axis='y', alpha=0.3)

        ax3 = axes[1, 0]
        inventory_amounts = {
            AlertType.NORMAL: 0,
            AlertType.SLUGGISH: 0,
            AlertType.STOCKOUT_RISK: 0
        }

        for analysis in analysis_list:
            inventory_amounts[analysis.alert_type] += analysis.inventory_amount

        amounts = [inventory_amounts[k] / 10000 for k in [AlertType.SLUGGISH, AlertType.STOCKOUT_RISK, AlertType.NORMAL]]
        ax3.bar(categories, amounts, color=bar_colors, alpha=0.7, edgecolor='darkgray')
        ax3.set_ylabel('库存金额 (万元)', fontsize=10)
        ax3.set_title('各类型库存金额', fontsize=12, fontweight='bold')
        ax3.grid(axis='y', alpha=0.3)

        for i, v in enumerate(amounts):
            ax3.text(i, v + max(amounts) * 0.02, f'{v:.2f}万', ha='center', fontsize=9)

        ax4 = axes[1, 1]
        ax4.axis('off')

        from core import InventoryAnalyzer
        analyzer = InventoryAnalyzer()
        summary = analyzer.get_summary_statistics(analysis_list)

        summary_text = f"""
库存预警分析报告
{'='*40}

总SKU数量: {summary['total_sku']}
正常商品: {summary['normal_count']} ({summary['normal_count']/summary['total_sku']*100:.1f}%)
呆滞商品: {summary['sluggish_count']} ({summary['sluggish_ratio']*100:.1f}%)
缺货风险: {summary['stockout_risk_count']} ({summary['stockout_risk_ratio']*100:.1f}%)

总库存量: {summary['total_inventory']:,.0f} 件
总库存金额: {summary['total_inventory_amount']:,.0f} 元
总日均销量: {summary['total_daily_sales']:,.1f} 件/天
平均周转天数: {summary['avg_turnover_days']:.1f} 天

{'='*40}
高风险预警:
- 呆滞商品占用资金: {inventory_amounts[AlertType.SLUGGISH]:,.0f} 元
- 缺货风险商品可能损失销量
        """

        ax4.text(0.05, 0.95, summary_text, transform=ax4.transAxes,
                 fontsize=10, verticalalignment='top',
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
