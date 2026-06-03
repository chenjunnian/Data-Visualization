#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = Path('/home/cjn/桌面/Data-Visualization')
MD_PATH = ROOT / '实验报告_分实验提交版.md'
DOCX_PATH = ROOT / '实验报告_分实验提交版.docx'
EXP1_DIR = ROOT / 'outputs' / 'experiment1'
EXP2_DIR = ROOT / 'outputs' / 'experiment2'
EXP1_CODE_PATH = ROOT / 'experiment1_alarm_analysis.py'
EXP2_CODE_PATH = ROOT / 'experiment2_missing_data.py'


def read_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def set_run_font(run, ascii_font='Times New Roman', east_asia_font='宋体', size=Pt(12), bold=False):
    run.font.name = ascii_font
    run.font.size = size
    run.font.bold = bold
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.append(rfonts)
    rfonts.set(qn('w:eastAsia'), east_asia_font)


def set_paragraph_compact(paragraph, line_spacing=1.15, space_before=0, space_after=3):
    fmt = paragraph.paragraph_format
    fmt.line_spacing = line_spacing
    fmt.space_before = Pt(space_before)
    fmt.space_after = Pt(space_after)


def add_text_paragraph(document, text, *, style=None, align=None, bold=False, size=12):
    paragraph = document.add_paragraph(style=style)
    if align is not None:
        paragraph.alignment = align
    run = paragraph.add_run(text)
    set_run_font(run, size=Pt(size), bold=bold)
    set_paragraph_compact(paragraph)
    return paragraph


def add_heading(document, text, level):
    paragraph = document.add_paragraph(style=f'Heading {level}')
    run = paragraph.add_run(text)
    set_run_font(run, east_asia_font='黑体', size=Pt(max(16 - level * 1.5, 11)), bold=True)
    set_paragraph_compact(paragraph, line_spacing=1.1, space_before=2, space_after=4)
    return paragraph


def add_bullets(document, items):
    for item in items:
        p = document.add_paragraph(style='List Bullet')
        run = p.add_run(item)
        set_run_font(run, size=Pt(10.5))
        set_paragraph_compact(p, line_spacing=1.1, space_before=0, space_after=1)


def add_numbered(document, items):
    for item in items:
        p = document.add_paragraph(style='List Number')
        run = p.add_run(item)
        set_run_font(run, size=Pt(10.5))
        set_paragraph_compact(p, line_spacing=1.1, space_before=0, space_after=1)


def add_table(document, headers, rows, col_widths=None, font_size=9.5):
    table = document.add_table(rows=1, cols=len(headers))
    table.style = 'Table Grid'
    hdr = table.rows[0].cells
    for i, text in enumerate(headers):
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(str(text))
        set_run_font(run, east_asia_font='黑体', size=Pt(font_size), bold=True)
        set_paragraph_compact(p, line_spacing=1.0, space_before=0, space_after=0)
        if col_widths:
            hdr[i].width = Cm(col_widths[i])
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            p = cells[i].paragraphs[0]
            run = p.add_run(str(value))
            set_run_font(run, size=Pt(font_size))
            set_paragraph_compact(p, line_spacing=1.0, space_before=0, space_after=0)
            if col_widths:
                cells[i].width = Cm(col_widths[i])
    return table


def add_image(document, path: Path, caption: str, width_cm: float = 14.8):
    add_text_paragraph(document, caption, align=WD_ALIGN_PARAGRAPH.CENTER, size=10, bold=True)
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    set_paragraph_compact(p, line_spacing=1.0, space_before=0, space_after=3)


def add_code_block(document, code: str):
    p = document.add_paragraph()
    run = p.add_run(code)
    set_run_font(run, ascii_font='Consolas', east_asia_font='等线', size=Pt(7.5))
    set_paragraph_compact(p, line_spacing=1.0, space_before=0, space_after=2)


def add_page_break(document):
    p = document.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)


def configure_document(document: Document):
    section = document.sections[0]
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.1)
    section.right_margin = Cm(2.1)
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)

    normal = document.styles['Normal']
    normal.font.name = 'Times New Roman'
    normal.font.size = Pt(10.5)
    normal._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')


def build_report_data():
    exp1_overview = read_json(EXP1_DIR / 'dataset_overview.json')
    exp1_main = pd.read_csv(EXP1_DIR / 'main_category_counts.csv').head(3)
    exp1_sub = pd.read_csv(EXP1_DIR / 'sub_category_counts.csv').head(3)
    exp1_hour = pd.read_csv(EXP1_DIR / 'hourly_counts.csv').sort_values('count', ascending=False).head(3)
    exp1_weekday = pd.read_csv(EXP1_DIR / 'weekday_counts.csv').sort_values('count', ascending=False).head(3)

    exp2_baseline = read_json(EXP2_DIR / 'baseline_metrics.json')
    exp2_results = pd.read_csv(EXP2_DIR / 'experiment2_results.csv')
    exp2_summary = read_json(EXP2_DIR / 'dataset_summary.json')

    return {
        'exp1_overview': exp1_overview,
        'exp1_main': exp1_main,
        'exp1_sub': exp1_sub,
        'exp1_hour': exp1_hour,
        'exp1_weekday': exp1_weekday,
        'exp2_baseline': exp2_baseline,
        'exp2_results': exp2_results,
        'exp2_summary': exp2_summary,
        'exp1_code': EXP1_CODE_PATH.read_text(encoding='utf-8'),
        'exp2_code': EXP2_CODE_PATH.read_text(encoding='utf-8'),
    }


def generate_markdown(data):
    exp1_overview = data['exp1_overview']
    exp2_baseline = data['exp2_baseline']
    exp2_results = data['exp2_results']
    exp1_main_rows = '\n'.join(
        f"| {i+1} | {row['bjlbmc']} | {int(row['count'])} |"
        for i, (_, row) in enumerate(data['exp1_main'].iterrows())
    )
    exp1_sub_rows = '\n'.join(
        f"| {i+1} | {row['bjlxmc']} | {int(row['count'])} |"
        for i, (_, row) in enumerate(data['exp1_sub'].iterrows())
    )
    exp1_hour_rows = '\n'.join(
        f"| {i+1} | {int(row['hour'])} | {int(row['count'])} |"
        for i, (_, row) in enumerate(data['exp1_hour'].iterrows())
    )
    exp1_weekday_rows = '\n'.join(
        f"| {i+1} | {row['weekday_cn']} | {int(row['count'])} |"
        for i, (_, row) in enumerate(data['exp1_weekday'].iterrows())
    )
    exp2_table_rows = '\n'.join(
        f"| {int(row['missing_rate']*100)}% | {row['method']} | {row['rmse_on_missing_cells']:.4f} | {row['precision_macro']:.4f} | {row['recall_macro']:.4f} | {row['f1_macro']:.4f} | {row['normalized_f1']:.4f} |"
        for _, row in exp2_results.iterrows()
    )

    md = f'''# 大数据分析与可视化实验报告（分实验提交版）

实验者：请填写本人姓名  
专业班级：请填写本人专业班级  
实验日期：请填写实验日期

## 实验一：报警数据分析与可视化

### 1. 实验目的

1. 掌握使用 `pandas` 读取和清洗 Excel 结构化数据的方法。
2. 学会从时间字段中提取小时、星期、日期等分析维度。
3. 通过统计与可视化发现报警数据中的类别分布和时间规律。

### 2. 实验环境

- Python 3.12
- `numpy`、`pandas`、`matplotlib`、`openpyxl`
- 输入数据：`bjsj(脱敏).xlsx`
- 源程序：`experiment1_alarm_analysis.py`

### 3. 实验内容与过程

1. 读取报警 Excel 数据。
2. 将 `bjsj` 转换为标准时间格式。
3. 对类别名称空值统一填为“未标注”。
4. 新增 `hour`、`date`、`weekday_cn` 等分析字段。
5. 统计报警大类、细分类、小时分布、星期分布和日期趋势。
6. 输出统计表并绘制结果图。

### 4. 关键结果

- 数据总量：`{exp1_overview['row_count']}` 条
- 时间范围：`{exp1_overview['time_min']}` 至 `{exp1_overview['time_max']}`
- 报警大类数量：`{exp1_overview['main_category_count']}`
- 报警细分类数量：`{exp1_overview['sub_category_count']}`

报警大类 Top3：

| 排名 | 报警大类 | 数量 |
|---|---|---:|
{exp1_main_rows}

报警细分类 Top3：

| 排名 | 报警细分类 | 数量 |
|---|---|---:|
{exp1_sub_rows}

高发时段 Top3：

| 排名 | 小时 | 数量 |
|---|---|---:|
{exp1_hour_rows}

星期分布 Top3：

| 排名 | 星期 | 数量 |
|---|---|---:|
{exp1_weekday_rows}

### 5. 结果截图

![报警大类 Top10](outputs/experiment1/top10_main_categories.png)

![报警细分类 Top10](outputs/experiment1/top10_sub_categories.png)

![报警小时分布](outputs/experiment1/hourly_distribution.png)

![报警星期分布](outputs/experiment1/weekday_distribution.png)

![报警日期趋势](outputs/experiment1/daily_trend.png)

### 6. 代码说明

本实验程序主要包括以下模块：

1. `load_dataset()`：读取 Excel 数据。
2. `clean_dataset()`：完成时间转换与缺失值处理。
3. `save_tables()`：导出统计结果表。
4. `plot_top_categories()`、`plot_top_subcategories()`、`plot_hourly_distribution()` 等函数：绘制图表。
5. `save_report_ready_summary()`：输出报告摘要。

核心代码路径：`experiment1_alarm_analysis.py`

### 7. 实验分析

本实验表明，报警数据具有明显的类别集中和时间聚集特征。`治安警情` 数量最高，说明该类事件在数据中最常见；`23` 时为最高发时段，说明夜间是重点关注时间段；`周四` 报警最多，说明警情在星期维度上也存在明显差异。通过统计图和趋势图，可以快速定位业务高频问题，为后续资源调度提供依据。

---

## 实验二：缺失值处理与下游分类预测

### 1. 实验目的

1. 掌握在训练集上人工构造缺失值的方法。
2. 比较均值填补、迭代统计填补和自编码器填补三种方法。
3. 从填补误差和下游分类性能两个角度评价填补方法。

### 2. 实验环境

- Python 3.12
- `numpy`、`pandas`、`scikit-learn`、`matplotlib`
- 数据集：`Iris`
- 源程序：`experiment2_missing_data.py`

### 3. 实验内容与过程

1. 载入完整 `Iris` 数据集。
2. 按 `7:3` 划分训练集和测试集。
3. 仅在训练集上分别按 `20%`、`40%`、`60%` 构造缺失值。
4. 分别采用 `mean`、`iterative_bayesian`、`autoencoder` 三种方法填补。
5. 使用统一的 `StandardScaler + LogisticRegression` 作为下游分类器。
6. 统计 `RMSE`、`Precision`、`Recall`、`F1` 与 `nF1`。

### 4. 数据划分与基线结果

- 训练集规模：`{data['exp2_summary']['train_shape'][0]}`
- 测试集规模：`{data['exp2_summary']['test_shape'][0]}`
- 基线 `Precision(macro)`：`{exp2_baseline['precision_macro']:.4f}`
- 基线 `Recall(macro)`：`{exp2_baseline['recall_macro']:.4f}`
- 基线 `F1(macro)`：`{exp2_baseline['f1_macro']:.4f}`

### 5. 对比结果

| 缺失率 | 填补方法 | RMSE | Precision | Recall | F1 | nF1 |
|---|---|---:|---:|---:|---:|---:|
{exp2_table_rows}

### 6. 结果截图

![RMSE 对比](outputs/experiment2/rmse_comparison.png)

![F1 对比](outputs/experiment2/f1_comparison.png)

![nF1 对比](outputs/experiment2/nf1_comparison.png)

### 7. 代码说明

本实验程序主要包括以下模块：

1. `create_missing_version()`：构造缺失数据。
2. `mean_impute()`：均值填补。
3. `iterative_bayesian_impute()`：经典统计迭代填补。
4. `autoencoder_impute()`：基于 `numpy` 的自编码器填补。
5. `evaluate_classifier()`：计算分类性能。
6. `calculate_normalized_f1()`：计算归一化下游指标 `nF1`。

核心代码路径：`experiment2_missing_data.py`

### 8. 实验分析

实验结果说明，评价缺失值填补方法时不能只看填补误差，还应同时关注其对下游任务的影响。在 `20%` 缺失率下，`mean` 方法的 `F1` 最高，甚至略高于基线；`iterative_bayesian` 则取得最低 `RMSE`，说明其填补值更接近原始真值。随着缺失率增大，三种方法的下游性能均出现下降，说明信息损失会直接影响分类能力。在当前小样本、低维数据场景中，复杂深度学习方法并未明显优于传统统计方法。

---

## 附录 A：实验一完整代码

```python
{data['exp1_code']}
```

## 附录 B：实验二完整代码

```python
{data['exp2_code']}
```
'''
    MD_PATH.write_text(md, encoding='utf-8')


def generate_docx(data):
    document = Document()
    configure_document(document)

    add_text_paragraph(document, '大数据分析与可视化实验报告', align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=16)
    add_text_paragraph(document, '分实验提交版', align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=13)
    add_text_paragraph(document, '实验者：请填写本人姓名    专业班级：请填写本人专业班级    实验日期：请填写实验日期', align=WD_ALIGN_PARAGRAPH.CENTER, size=10.5)

    add_heading(document, '实验一：报警数据分析与可视化', 1)
    add_heading(document, '1. 实验目的', 2)
    add_numbered(document, [
        '掌握使用 pandas 读取和清洗 Excel 结构化数据的方法。',
        '学会从时间字段中提取小时、星期、日期等分析维度。',
        '通过统计与可视化发现报警数据中的类别分布和时间规律。',
    ])

    add_heading(document, '2. 实验环境', 2)
    add_bullets(document, [
        'Python 3.12',
        'numpy、pandas、matplotlib、openpyxl',
        '输入数据：bjsj(脱敏).xlsx',
        '源程序：experiment1_alarm_analysis.py',
    ])

    add_heading(document, '3. 实验内容与过程', 2)
    add_numbered(document, [
        '读取报警 Excel 数据。',
        '将 bjsj 转换为标准时间格式。',
        '对类别名称空值统一填为“未标注”。',
        '新增 hour、date、weekday_cn 等分析字段。',
        '统计报警大类、细分类、小时分布、星期分布和日期趋势。',
        '输出统计表并绘制结果图。',
    ])

    add_heading(document, '4. 关键结果', 2)
    add_bullets(document, [
        f"数据总量：{data['exp1_overview']['row_count']} 条",
        f"时间范围：{data['exp1_overview']['time_min']} 至 {data['exp1_overview']['time_max']}",
        f"报警大类数量：{data['exp1_overview']['main_category_count']}",
        f"报警细分类数量：{data['exp1_overview']['sub_category_count']}",
    ])
    add_text_paragraph(document, '报警大类 Top3', bold=True, size=10.5)
    add_table(document, ['排名', '报警大类', '数量'], [
        [i + 1, row['bjlbmc'], int(row['count'])] for i, (_, row) in enumerate(data['exp1_main'].iterrows())
    ], col_widths=[1.5, 7.0, 2.0])
    add_text_paragraph(document, '报警细分类 Top3', bold=True, size=10.5)
    add_table(document, ['排名', '报警细分类', '数量'], [
        [i + 1, row['bjlxmc'], int(row['count'])] for i, (_, row) in enumerate(data['exp1_sub'].iterrows())
    ], col_widths=[1.5, 7.0, 2.0])
    add_text_paragraph(document, '高发时段 Top3', bold=True, size=10.5)
    add_table(document, ['排名', '小时', '数量'], [
        [i + 1, int(row['hour']), int(row['count'])] for i, (_, row) in enumerate(data['exp1_hour'].iterrows())
    ], col_widths=[1.5, 3.0, 2.0])
    add_text_paragraph(document, '星期分布 Top3', bold=True, size=10.5)
    add_table(document, ['排名', '星期', '数量'], [
        [i + 1, row['weekday_cn'], int(row['count'])] for i, (_, row) in enumerate(data['exp1_weekday'].iterrows())
    ], col_widths=[1.5, 3.0, 2.0])

    add_heading(document, '5. 结果截图', 2)
    add_image(document, EXP1_DIR / 'top10_main_categories.png', '图 1-1 报警大类 Top10')
    add_image(document, EXP1_DIR / 'top10_sub_categories.png', '图 1-2 报警细分类 Top10')
    add_image(document, EXP1_DIR / 'hourly_distribution.png', '图 1-3 报警小时分布')
    add_image(document, EXP1_DIR / 'weekday_distribution.png', '图 1-4 报警星期分布')
    add_image(document, EXP1_DIR / 'daily_trend.png', '图 1-5 报警日期趋势')

    add_heading(document, '6. 代码说明', 2)
    add_numbered(document, [
        'load_dataset()：读取 Excel 数据。',
        'clean_dataset()：完成时间转换与缺失值处理。',
        'save_tables()：导出统计结果表。',
        'plot_top_categories()、plot_top_subcategories()、plot_hourly_distribution() 等函数：绘制图表。',
        'save_report_ready_summary()：输出报告摘要。',
    ])
    add_text_paragraph(document, '实验一完整代码见附录 A。', size=10.5)

    add_heading(document, '7. 实验分析', 2)
    add_text_paragraph(document, '本实验表明，报警数据具有明显的类别集中和时间聚集特征。治安警情数量最高，说明该类事件在数据中最常见；23 时为最高发时段，说明夜间是重点关注时间段；周四报警最多，说明警情在星期维度上也存在明显差异。通过统计图和趋势图，可以快速定位业务高频问题，为后续资源调度提供依据。', size=10.5)

    add_page_break(document)

    add_heading(document, '实验二：缺失值处理与下游分类预测', 1)
    add_heading(document, '1. 实验目的', 2)
    add_numbered(document, [
        '掌握在训练集上人工构造缺失值的方法。',
        '比较均值填补、迭代统计填补和自编码器填补三种方法。',
        '从填补误差和下游分类性能两个角度评价填补方法。',
    ])

    add_heading(document, '2. 实验环境', 2)
    add_bullets(document, [
        'Python 3.12',
        'numpy、pandas、scikit-learn、matplotlib',
        '数据集：Iris',
        '源程序：experiment2_missing_data.py',
    ])

    add_heading(document, '3. 实验内容与过程', 2)
    add_numbered(document, [
        '载入完整 Iris 数据集。',
        '按 7:3 划分训练集和测试集。',
        '仅在训练集上分别按 20%、40%、60% 构造缺失值。',
        '分别采用 mean、iterative_bayesian、autoencoder 三种方法填补。',
        '使用统一的 StandardScaler + LogisticRegression 作为下游分类器。',
        '统计 RMSE、Precision、Recall、F1 与 nF1。',
    ])

    add_heading(document, '4. 数据划分与基线结果', 2)
    add_bullets(document, [
        f"训练集规模：{data['exp2_summary']['train_shape'][0]}",
        f"测试集规模：{data['exp2_summary']['test_shape'][0]}",
        f"基线 Precision(macro)：{data['exp2_baseline']['precision_macro']:.4f}",
        f"基线 Recall(macro)：{data['exp2_baseline']['recall_macro']:.4f}",
        f"基线 F1(macro)：{data['exp2_baseline']['f1_macro']:.4f}",
    ])

    add_heading(document, '5. 对比结果', 2)
    add_table(document, ['缺失率', '方法', 'RMSE', 'Precision', 'Recall', 'F1', 'nF1'], [
        [f"{int(row['missing_rate'] * 100)}%", row['method'], f"{row['rmse_on_missing_cells']:.4f}", f"{row['precision_macro']:.4f}", f"{row['recall_macro']:.4f}", f"{row['f1_macro']:.4f}", f"{row['normalized_f1']:.4f}"]
        for _, row in data['exp2_results'].iterrows()
    ], col_widths=[1.7, 3.2, 2.0, 2.1, 2.0, 1.8, 1.8], font_size=8.5)

    add_heading(document, '6. 结果截图', 2)
    add_image(document, EXP2_DIR / 'rmse_comparison.png', '图 2-1 不同方法的 RMSE 对比')
    add_image(document, EXP2_DIR / 'f1_comparison.png', '图 2-2 不同方法的 F1 对比')
    add_image(document, EXP2_DIR / 'nf1_comparison.png', '图 2-3 不同方法的 nF1 对比')

    add_heading(document, '7. 代码说明', 2)
    add_numbered(document, [
        'create_missing_version()：构造缺失数据。',
        'mean_impute()：均值填补。',
        'iterative_bayesian_impute()：经典统计迭代填补。',
        'autoencoder_impute()：基于 numpy 的自编码器填补。',
        'evaluate_classifier()：计算分类性能。',
        'calculate_normalized_f1()：计算归一化下游指标 nF1。',
    ])
    add_text_paragraph(document, '实验二完整代码见附录 B。', size=10.5)

    add_heading(document, '8. 实验分析', 2)
    add_text_paragraph(document, '实验结果说明，评价缺失值填补方法时不能只看填补误差，还应同时关注其对下游任务的影响。在 20% 缺失率下，mean 方法的 F1 最高，甚至略高于基线；iterative_bayesian 则取得最低 RMSE，说明其填补值更接近原始真值。随着缺失率增大，三种方法的下游性能均出现下降，说明信息损失会直接影响分类能力。在当前小样本、低维数据场景中，复杂深度学习方法并未明显优于传统统计方法。', size=10.5)

    add_page_break(document)
    add_heading(document, '附录 A：实验一完整代码', 1)
    add_code_block(document, data['exp1_code'])

    add_page_break(document)
    add_heading(document, '附录 B：实验二完整代码', 1)
    add_code_block(document, data['exp2_code'])

    document.save(DOCX_PATH)


def main():
    data = build_report_data()
    generate_markdown(data)
    generate_docx(data)


if __name__ == '__main__':
    main()
