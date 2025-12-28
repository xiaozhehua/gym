import os
import pandas as pd
import matplotlib
matplotlib.use('TkAgg')  # 更改后端为 TkAgg
import matplotlib.pyplot as plt
from matplotlib import rcParams
from mlxtend.frequent_patterns import apriori
from mlxtend.frequent_patterns import association_rules
from sqlalchemy import create_engine
from prophet import Prophet
import matplotlib.dates as mdates
# 设置中文字体
rcParams['font.sans-serif'] = ['SimHei']
rcParams['axes.unicode_minus'] = False
# 输出图片目录
output_dir = os.getcwd()
os.makedirs(output_dir, exist_ok=True)
# 连接数据库
def connect_to_db():
    engine = create_engine('mysql+pymysql://root:123456@localhost/gym')
    return engine

# 从数据库加载数据
def load_data_from_db():
    engine = connect_to_db()
    data = pd.read_sql('SELECT * FROM class_order', con=engine)
    return data

class_order = load_data_from_db()

# 准备数据进行关联分析
# 转换为适合的格式（每个会员的课程购买记录）
basket = class_order.groupby(['member_account', 'class_name'])['class_name'].count().unstack().fillna(0)
basket = basket > 0  # 转为布尔类型

# 使用Apriori算法寻找频繁项集
frequent_itemsets = apriori(basket, min_support=0.2, use_colnames=True)
frequent_itemsets.sort_values(by='support', ascending=False, inplace=True)

# 确保frequent_itemsets包含正确的索引
def validate_frequent_itemsets(itemsets):
    if 'itemsets' not in itemsets.columns or 'support' not in itemsets.columns:
        raise ValueError("frequent_itemsets 数据格式不正确，必须包含 'itemsets' 和 'support' 列。")

validate_frequent_itemsets(frequent_itemsets)

# 生成关联规则
association_rules_result = association_rules(
    frequent_itemsets,
    metric="lift",
    min_threshold=1.0,
    num_itemsets=len(frequent_itemsets)  # 添加 num_itemsets 参数
)
association_rules_result.sort_values(by='lift', ascending=False, inplace=True)

# 提取推荐套餐（基于关联规则）
def extract_packages(rules):
    packages = []
    for _, row in rules.iterrows():
        package = {
            "套餐名称": f"{row['antecedents']} 推荐 {row['consequents']}",
            "支持度": row['support'],
            "置信度": row['confidence'],
            "提升度": row['lift']
        }
        packages.append(package)
    return pd.DataFrame(packages)

recommended_packages = extract_packages(association_rules_result)

# 可视化频繁项集
plt.figure(figsize=(10, 6))
top_itemsets = frequent_itemsets.head(10)  # 仅显示前10项
bars = plt.bar(top_itemsets['itemsets'].astype(str), top_itemsets['support'], color='skyblue')
plt.title('频繁项集支持度分布', fontsize=16)
plt.xlabel('频繁项集', fontsize=14)
plt.ylabel('支持度', fontsize=14)
plt.xticks(rotation=45, fontsize=12)
plt.tight_layout()

# 添加数据标签
for bar in bars:
    plt.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), f"{bar.get_height():.2f}", ha='center', va='bottom', fontsize=10)

# 保存频繁项集图
pinfan_path = os.path.join(output_dir, "pinfan.png")
plt.savefig(pinfan_path)
plt.show()  # 展示图片
plt.close()

# 可视化关联规则提升度
plt.figure(figsize=(12, 8))
scatter = plt.scatter(
    association_rules_result['support'],
    association_rules_result['confidence'],
    s=association_rules_result['lift'] * 50,  # 用提升度调整点的大小
    c=association_rules_result['lift'],
    cmap='viridis', alpha=0.8
)
plt.colorbar(label='提升度', orientation='vertical')
plt.title('关联规则支持度 vs 置信度', fontsize=16)
plt.xlabel('支持度', fontsize=14)
plt.ylabel('置信度', fontsize=14)

# 标记提升度最高的几条规则
top_rules = association_rules_result.nlargest(5, 'lift')
for _, rule in top_rules.iterrows():
    plt.text(rule['support'], rule['confidence'], f"{rule['antecedents']}→{rule['consequents']}", fontsize=10, ha='right')

# 保存关联规则图
taocan_path = os.path.join(output_dir, "taocan.png")
plt.savefig(taocan_path)
plt.show()  # 展示图片
plt.close()

# 输出推荐结果
def display_dataframe_to_user(name, dataframe):
    print(f"\n{name}:")
    print(dataframe)

display_dataframe_to_user(name="推荐套餐分析（关联分析）", dataframe=recommended_packages)

# 时间序列分析预测
# 修正日期格式
class_order['class_begin'] = pd.to_datetime(class_order['class_begin'].str.replace('年', '-').str.replace('月', '-').str.replace('日', ''), errors='coerce')
time_series_data = class_order.groupby(class_order['class_begin'].dt.date).size().reset_index(name='count')
time_series_data.columns = ['ds', 'y']  # Prophet 要求的列名

# 创建 Prophet 模型
model = Prophet()
model.fit(time_series_data)

# 预测未来趋势
future = model.make_future_dataframe(periods=30)  # 预测未来30天
forecast = model.predict(future)

# 可视化历史数据和预测结果
plt.figure(figsize=(12, 6))
plt.plot(time_series_data['ds'], time_series_data['y'], label='历史数据', color='blue')
plt.plot(forecast['ds'], forecast['yhat'], label='预测数据', color='orange')
plt.fill_between(forecast['ds'], forecast['yhat_lower'], forecast['yhat_upper'], color='orange', alpha=0.2, label='预测区间')
plt.title('课程报名趋势预测', fontsize=16)
plt.xlabel('日期', fontsize=14)
plt.ylabel('报名人数', fontsize=14)
plt.legend(fontsize=12)
plt.grid(True)
plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
plt.gca().xaxis.set_major_locator(mdates.WeekdayLocator(interval=1))
plt.xticks(rotation=45)
plt.tight_layout()

# 保存趋势预测图
yuce_path = os.path.join(output_dir, "yuce.png")
plt.savefig(yuce_path)
plt.show()  # 展示图片
plt.close()