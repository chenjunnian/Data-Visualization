# 大数据分析与可视化实验说明

这个目录现在已经补齐了两个可直接运行的 Python 实验脚本，并且每个脚本都加了大量面向初学者的中文注释。

你可以把这个项目理解成两部分：

1. `experiment1_alarm_analysis.py`
   对 `bjsj(脱敏).xlsx` 报警数据做清洗、统计分析和可视化。
2. `experiment2_missing_data.py`
   按实验指导书要求，在 `Iris` 数据集上构造缺失值，比较不同填补方法对下游分类任务的影响。

## 目录说明

```text
Data-Visualization/
├── .venv/                           # 本地虚拟环境
├── experiment1_alarm_analysis.py    # 实验 1：报警数据分析
├── experiment2_missing_data.py      # 实验 2：缺失值填补实验
├── requirements.txt                 # Python 依赖列表
├── README.md                        # 本说明文件
├── 实验报告.md                       # 完整实验报告（Markdown 版）
├── 实验报告.docx                     # 完整实验报告（Word 版）
└── outputs/
    ├── experiment1/                 # 实验 1 输出结果
    └── experiment2/                 # 实验 2 输出结果
```

## 先看实验 1：报警数据分析

脚本文件：`experiment1_alarm_analysis.py`

这个脚本做了什么：

1. 用 `pandas.read_excel()` 读取 Excel 数据。
2. 把 `bjsj` 列转换成真正的时间格式。
3. 处理缺失的类别名称，避免画图时报错。
4. 新增 `hour`、`weekday_cn`、`date` 这些辅助字段。
5. 统计报警大类、报警细分类、小时分布、星期分布、日期趋势。
6. 自动导出 CSV 表格和 PNG 图。

### 主要输入

- `bjsj(脱敏).xlsx`

### 主要输出

在 `outputs/experiment1/` 目录下：

- `dataset_overview.json`
- `main_category_counts.csv`
- `sub_category_counts.csv`
- `hourly_counts.csv`
- `weekday_counts.csv`
- `daily_counts.csv`
- `top10_main_categories.png`
- `top10_sub_categories.png`
- `hourly_distribution.png`
- `weekday_distribution.png`
- `daily_trend.png`
- `summary.txt`

### 代码怎么读

如果你是小白，建议按这个顺序读：

1. `main()`：看程序总流程。
2. `load_dataset()`：看数据是怎么读进来的。
3. `clean_dataset()`：看清洗步骤。
4. `save_tables()`：看统计表是怎么生成的。
5. `plot_...()` 这些函数：看图是怎么画的。

## 再看实验 2：缺失值填补与下游预测

脚本文件：`experiment2_missing_data.py`

这个脚本严格按照“缺失数据处理实验指导书”的要求实现。

它做了什么：

1. 加载 `Iris` 完整数据集。
2. 按 `7:3` 划分训练集和测试集。
3. 只在训练集上构造缺失值，缺失率分别为 `20%`、`40%`、`60%`。
4. 对缺失训练集使用 3 种填补方法：
   - `mean`：均值填补
   - `iterative_bayesian`：基于 `BayesianRidge` 的经典统计填补
   - `autoencoder`：手写 `numpy` 自编码器的“深度学习填补”
5. 使用同一个下游模型 `LogisticRegression` 做分类预测。
6. 评估：
   - 填补误差 `RMSE`
   - 分类 `Precision`
   - 分类 `Recall`
   - 分类 `F1`
   - 归一化下游性能 `nF1`

### 主要输出

在 `outputs/experiment2/` 目录下：

- `dataset_summary.json`
- `baseline_metrics.json`
- `experiment2_results.csv`
- `rmse_comparison.png`
- `f1_comparison.png`
- `nf1_comparison.png`
- `summary.txt`

### 代码怎么读

如果你刚学机器学习，建议按这个顺序读：

1. `main()`：看总流程。
2. `load_dataset()` 和 `split_dataset()`：看数据准备。
3. `create_missing_version()`：看如何人工制造缺失值。
4. `mean_impute()`：先理解最简单的填补。
5. `iterative_bayesian_impute()`：理解经典统计填补。
6. `autoencoder_impute()`：理解深度学习式填补。
7. `evaluate_classifier()`：看如何评估下游分类效果。
8. `calculate_normalized_f1()`：看实验指导书里的 `nF1` 怎么实现。

## 如何运行

### 1. 创建虚拟环境

```bash
python3 -m venv .venv
```

### 2. 安装依赖

```bash
.venv/bin/pip install -r requirements.txt
```

### 3. 运行实验 1

```bash
.venv/bin/python experiment1_alarm_analysis.py
```

### 4. 运行实验 2

```bash
.venv/bin/python experiment2_missing_data.py
```

## 已得到的关键结果

### 实验 1：报警数据分析

- 数据总量：`924` 条
- 时间范围：`2024-01-24 00:10:43` 到 `2024-04-11 23:59:47`
- 报警大类最多的是：`治安警情`，`320` 条
- 报警细分类最多的是：`盗窃`，`40` 条
- 最繁忙时段是：`23` 时，`102` 条
- 报警最多的星期是：`周四`，`473` 条

### 实验 2：缺失值填补

- 完整训练集基线模型 `F1(macro)`：`0.9107`
- 最低填补误差 `RMSE`：
  `iterative_bayesian` 在 `20%` 缺失率下达到 `0.4831`
- 最高下游 `F1`：
  `mean` 在 `20%` 缺失率下达到 `0.9327`
- 最高归一化下游性能 `nF1`：
  `mean` 在 `20%` 缺失率下达到 `1.0280`

## 关于“为什么代码里注释很多”

你要求“给小白能够看明白”，所以代码里专门保留了这几种注释：

1. 解释“这一步在做什么”。
2. 解释“为什么要这样做”。
3. 解释“这个函数的输入输出分别是什么”。
4. 解释“这一步和实验指导书的哪一条要求对应”。

这样做的好处是：

- 你后面交实验时更容易讲清楚过程。
- 你以后复习时，不需要重新猜代码含义。
- 如果老师问细节，你可以顺着注释往下讲。

## 建议你交作业前做的事

1. 打开 `实验报告.md` 或 `实验报告.docx`。
2. 把“实验者 / 专业班级 / 实验日期”改成你自己的信息。
3. 如果老师要求截图，把 `outputs/experiment1/` 和 `outputs/experiment2/` 中的图插入报告。
4. 如果老师要求只交某一个实验，可以只保留对应部分。

## 备注

- 旧版 `大数据分析与可视化实验指导书-大数据分析.doc` 在当前环境中无法完整提取正文，但结合其文件名、数据内容和关键词，已经按典型数据分析可视化实验完成了报警数据部分。
- `experiment2_missing_data.py` 中的自编码器是为了教学可读性手写的 `numpy` 版本，不依赖 `PyTorch`，更适合课堂展示和阅读。
