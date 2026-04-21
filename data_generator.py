import random
from typing import List
from core import SKUData


class SKUDataGenerator:
    def __init__(self):
        self.sku_counter = 0
        self.product_categories = [
            "电子产品", "服装", "家居用品", "食品饮料", "美妆个护",
            "办公用品", "运动器材", "玩具礼品", "汽配用品", "图书音像"
        ]
        self.product_names = {
            "电子产品": ["智能手机", "平板电脑", "蓝牙耳机", "智能手表", "充电宝"],
            "服装": ["T恤", "牛仔裤", "连衣裙", "夹克", "运动鞋"],
            "家居用品": ["枕头", "台灯", "收纳盒", "床上四件套", "窗帘"],
            "食品饮料": ["牛奶", "面包", "咖啡", "果汁", "零食大礼包"],
            "美妆个护": ["洗面奶", "面膜", "口红", "洗发水", "沐浴露"],
            "办公用品": ["笔记本", "钢笔", "文件夹", "订书机", "计算器"],
            "运动器材": ["瑜伽垫", "哑铃", "跳绳", "篮球", "跑步机"],
            "玩具礼品": ["毛绒玩具", "乐高积木", "遥控车", "芭比娃娃", "拼图"],
            "汽配用品": ["机油", "刹车片", "轮胎", "雨刷", "车载充电器"],
            "图书音像": ["小说", "教材", "杂志", "CD", "DVD"]
        }

    def generate_sku_id(self) -> str:
        self.sku_counter += 1
        return f"SKU{self.sku_counter:04d}"

    def generate_product_name(self) -> tuple:
        category = random.choice(self.product_categories)
        product = random.choice(self.product_names[category])
        variants = ["-A", "-B", "-C", "-D", "-E", "-F", "-G", "-H", "-I", "-J"]
        variant = random.choice(variants)
        return f"{product}{variant}", category

    def generate_unit_price(self, category: str) -> float:
        price_ranges = {
            "电子产品": (500, 5000),
            "服装": (50, 500),
            "家居用品": (20, 300),
            "食品饮料": (10, 200),
            "美妆个护": (30, 500),
            "办公用品": (5, 100),
            "运动器材": (50, 2000),
            "玩具礼品": (20, 500),
            "汽配用品": (50, 1000),
            "图书音像": (20, 200)
        }
        min_price, max_price = price_ranges.get(category, (50, 500))
        return round(random.uniform(min_price, max_price), 2)

    def generate_normal_sku(self) -> SKUData:
        sku_id = self.generate_sku_id()
        sku_name, category = self.generate_product_name()
        unit_price = self.generate_unit_price(category)

        safety_stock_days = random.randint(7, 30)

        sales_forecast = random.randint(100, 2000)
        daily_sales = sales_forecast / 30

        target_turnover_ratio = random.uniform(0.6, 1.4)
        target_turnover_days = safety_stock_days * target_turnover_ratio
        desired_ending_inventory = daily_sales * target_turnover_days

        initial_inventory = random.randint(
            int(max(0, desired_ending_inventory - 200)),
            int(desired_ending_inventory + 500)
        )
        outbound_quantity = random.randint(
            int(sales_forecast * 0.8),
            int(sales_forecast * 1.2)
        )
        inbound_quantity = int(desired_ending_inventory - initial_inventory + outbound_quantity)
        inbound_quantity = max(0, inbound_quantity)

        return SKUData(
            sku_id=sku_id,
            sku_name=sku_name,
            initial_inventory=float(initial_inventory),
            inbound_quantity=float(inbound_quantity),
            outbound_quantity=float(outbound_quantity),
            sales_forecast=float(sales_forecast),
            unit_price=unit_price,
            safety_stock_days=float(safety_stock_days)
        )

    def generate_sluggish_sku(self) -> SKUData:
        sku_id = self.generate_sku_id()
        sku_name, category = self.generate_product_name()
        unit_price = self.generate_unit_price(category)

        safety_stock_days = random.randint(7, 30)

        sales_forecast = random.randint(0, 100)

        initial_inventory = random.randint(500, 5000)
        inbound_quantity = random.randint(0, 200)
        outbound_quantity = random.randint(0, 50)

        return SKUData(
            sku_id=sku_id,
            sku_name=f"[呆滞]{sku_name}",
            initial_inventory=float(initial_inventory),
            inbound_quantity=float(inbound_quantity),
            outbound_quantity=float(outbound_quantity),
            sales_forecast=float(sales_forecast),
            unit_price=unit_price,
            safety_stock_days=float(safety_stock_days)
        )

    def generate_stockout_risk_sku(self) -> SKUData:
        sku_id = self.generate_sku_id()
        sku_name, category = self.generate_product_name()
        unit_price = self.generate_unit_price(category)

        safety_stock_days = random.randint(7, 30)

        sales_forecast = random.randint(2000, 10000)
        daily_sales = sales_forecast / 30

        target_turnover_ratio = random.uniform(0.1, 0.4)
        target_turnover_days = safety_stock_days * target_turnover_ratio
        desired_ending_inventory = daily_sales * target_turnover_days
        desired_ending_inventory = max(0, desired_ending_inventory)

        initial_inventory = random.randint(0, int(desired_ending_inventory + 100))
        outbound_quantity = random.randint(
            int(sales_forecast * 0.9),
            int(sales_forecast * 1.5)
        )
        inbound_quantity = int(desired_ending_inventory - initial_inventory + outbound_quantity)
        inbound_quantity = max(0, inbound_quantity)

        return SKUData(
            sku_id=sku_id,
            sku_name=f"[缺货风险]{sku_name}",
            initial_inventory=float(initial_inventory),
            inbound_quantity=float(inbound_quantity),
            outbound_quantity=float(outbound_quantity),
            sales_forecast=float(sales_forecast),
            unit_price=unit_price,
            safety_stock_days=float(safety_stock_days)
        )

    def generate_batch(self, total_count: int = 50) -> List[SKUData]:
        self.sku_counter = 0

        normal_count = int(total_count * 0.6)
        sluggish_count = int(total_count * 0.25)
        stockout_risk_count = total_count - normal_count - sluggish_count

        sku_list = []

        for _ in range(normal_count):
            sku_list.append(self.generate_normal_sku())

        for _ in range(sluggish_count):
            sku_list.append(self.generate_sluggish_sku())

        for _ in range(stockout_risk_count):
            sku_list.append(self.generate_stockout_risk_sku())

        random.shuffle(sku_list)

        return sku_list

    def save_to_csv(self, sku_list: List[SKUData], filename: str = "sku_data.csv"):
        import csv
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'sku_id', 'sku_name', 'initial_inventory', 'inbound_quantity',
                'outbound_quantity', 'sales_forecast', 'unit_price', 'safety_stock_days'
            ])
            writer.writeheader()
            for sku in sku_list:
                writer.writerow({
                    'sku_id': sku.sku_id,
                    'sku_name': sku.sku_name,
                    'initial_inventory': sku.initial_inventory,
                    'inbound_quantity': sku.inbound_quantity,
                    'outbound_quantity': sku.outbound_quantity,
                    'sales_forecast': sku.sales_forecast,
                    'unit_price': sku.unit_price,
                    'safety_stock_days': sku.safety_stock_days
                })
        print(f"数据已保存到: {filename}")

    def load_from_csv(self, filename: str = "sku_data.csv") -> List[SKUData]:
        import csv
        sku_list = []
        with open(filename, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                sku_list.append(SKUData(
                    sku_id=row['sku_id'],
                    sku_name=row['sku_name'],
                    initial_inventory=float(row['initial_inventory']),
                    inbound_quantity=float(row['inbound_quantity']),
                    outbound_quantity=float(row['outbound_quantity']),
                    sales_forecast=float(row['sales_forecast']),
                    unit_price=float(row['unit_price']),
                    safety_stock_days=float(row['safety_stock_days'])
                ))
        return sku_list
