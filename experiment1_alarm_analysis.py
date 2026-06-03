#!/usr/bin/env python3
"""实验 1: 对脱敏报警数据进行清洗、统计分析与可视化。

说明:
- 目录中的旧版 .doc 指导书无法在当前环境中完整提取文本，
  但结合文件名、关键词和数据字段，可以确定这是一份典型的
  数据分析 / 可视化实验数据。
- 因此，这个脚本围绕最常见也最合理的实验目标展开:
  读取 Excel 数据、清洗时间字段、统计警情类别、分析高发时段，
  并生成可以直接放进实验报告里的图表和表格。
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


DATA_PATH = Path("bjsj(脱敏).xlsx")
OUTPUT_DIR = Path("outputs/experiment1")


def configure_matplotlib() -> None:
    """配置中文字体。"""

    plt.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def ensure_output_dir() -> None:
    """创建输出目录。"""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_dataset() -> pd.DataFrame:
    """读取 Excel 数据。

    如果你是新手，可以把这一步理解成:
    “把 Excel 表格搬进 Python，变成一个可以随时筛选和统计的表”。
    """

    dataframe = pd.read_excel(DATA_PATH)
    return dataframe


def clean_dataset(dataframe: pd.DataFrame) -> pd.DataFrame:
    """做一些最基础但非常重要的数据清洗。"""

    cleaned = dataframe.copy()

    # 把报警时间转成真正的日期时间格式，后续才能提取小时、星期几。
    cleaned["bjsj"] = pd.to_datetime(cleaned["bjsj"], errors="coerce")

    # 用“未标注”替换空类别，避免画图时丢失这些记录。
    for column in ["bjlbmc", "bjlxmc", "bjxlmc"]:
        if column in cleaned.columns:
            cleaned[column] = cleaned[column].fillna("未标注")

    # 为后续的统计专门新增几个更容易分析的字段。
    cleaned["date"] = cleaned["bjsj"].dt.date
    cleaned["hour"] = cleaned["bjsj"].dt.hour
    cleaned["weekday"] = cleaned["bjsj"].dt.day_name()
    cleaned["weekday_cn"] = cleaned["bjsj"].dt.dayofweek.map(
        {
            0: "周一",
            1: "周二",
            2: "周三",
            3: "周四",
            4: "周五",
            5: "周六",
            6: "周日",
        }
    )

    return cleaned


def save_overview(dataframe: pd.DataFrame) -> None:
    """保存数据集总览信息。"""

    overview = {
        "row_count": int(len(dataframe)),
        "column_count": int(len(dataframe.columns)),
        "columns": list(dataframe.columns),
        "time_min": str(dataframe["bjsj"].min()),
        "time_max": str(dataframe["bjsj"].max()),
        "main_category_count": int(dataframe["bjlbmc"].nunique()),
        "sub_category_count": int(dataframe["bjlxmc"].nunique()),
    }
    (OUTPUT_DIR / "dataset_overview.json").write_text(
        json.dumps(overview, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def save_tables(dataframe: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """生成后续报告最常用的统计表。"""

    main_category_counts = (
        dataframe["bjlbmc"].value_counts().rename_axis("bjlbmc").reset_index(name="count")
    )
    sub_category_counts = (
        dataframe["bjlxmc"].value_counts().rename_axis("bjlxmc").reset_index(name="count")
    )
    hourly_counts = (
        dataframe["hour"].value_counts().sort_index().rename_axis("hour").reset_index(name="count")
    )
    weekday_order = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    weekday_counts = (
        dataframe["weekday_cn"]
        .value_counts()
        .reindex(weekday_order)
        .fillna(0)
        .astype(int)
        .rename_axis("weekday_cn")
        .reset_index(name="count")
    )
    daily_counts = (
        dataframe["date"].value_counts().sort_index().rename_axis("date").reset_index(name="count")
    )

    heatmap_table = (
        dataframe.pivot_table(
            index="bjlbmc",
            columns="hour",
            values="bjnr",
            aggfunc="count",
            fill_value=0,
        )
        .sort_index()
        .sort_index(axis=1)
    )

    main_category_counts.to_csv(
        OUTPUT_DIR / "main_category_counts.csv", index=False, encoding="utf-8-sig"
    )
    sub_category_counts.to_csv(
        OUTPUT_DIR / "sub_category_counts.csv", index=False, encoding="utf-8-sig"
    )
    hourly_counts.to_csv(OUTPUT_DIR / "hourly_counts.csv", index=False, encoding="utf-8-sig")
    weekday_counts.to_csv(OUTPUT_DIR / "weekday_counts.csv", index=False, encoding="utf-8-sig")
    daily_counts.to_csv(OUTPUT_DIR / "daily_counts.csv", index=False, encoding="utf-8-sig")
    heatmap_table.to_csv(OUTPUT_DIR / "category_hour_heatmap.csv", encoding="utf-8-sig")

    return {
        "main_category_counts": main_category_counts,
        "sub_category_counts": sub_category_counts,
        "hourly_counts": hourly_counts,
        "weekday_counts": weekday_counts,
        "daily_counts": daily_counts,
        "heatmap_table": heatmap_table,
    }


def plot_top_categories(main_category_counts: pd.DataFrame) -> None:
    """绘制大类警情 Top 10 柱状图。"""

    configure_matplotlib()
    top10 = main_category_counts.head(10)
    plt.figure(figsize=(10, 6))
    plt.bar(top10["bjlbmc"], top10["count"], color="#4C72B0")
    plt.title("报警大类 Top 10")
    plt.xlabel("报警大类")
    plt.ylabel("数量")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "top10_main_categories.png", dpi=200)
    plt.close()


def plot_top_subcategories(sub_category_counts: pd.DataFrame) -> None:
    """绘制细分类 Top 10 柱状图。"""

    configure_matplotlib()
    top10 = sub_category_counts.head(10)
    plt.figure(figsize=(10, 6))
    plt.bar(top10["bjlxmc"], top10["count"], color="#55A868")
    plt.title("报警细分类 Top 10")
    plt.xlabel("报警细分类")
    plt.ylabel("数量")
    plt.xticks(rotation=35, ha="right")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "top10_sub_categories.png", dpi=200)
    plt.close()


def plot_hourly_distribution(hourly_counts: pd.DataFrame) -> None:
    """绘制按小时统计的折线图。"""

    configure_matplotlib()
    plt.figure(figsize=(10, 5))
    plt.plot(hourly_counts["hour"], hourly_counts["count"], marker="o", linewidth=2)
    plt.title("报警数量的小时分布")
    plt.xlabel("小时")
    plt.ylabel("数量")
    plt.xticks(range(0, 24))
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "hourly_distribution.png", dpi=200)
    plt.close()


def plot_weekday_distribution(weekday_counts: pd.DataFrame) -> None:
    """绘制星期分布柱状图。"""

    configure_matplotlib()
    plt.figure(figsize=(8, 5))
    plt.bar(weekday_counts["weekday_cn"], weekday_counts["count"], color="#C44E52")
    plt.title("报警数量的星期分布")
    plt.xlabel("星期")
    plt.ylabel("数量")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "weekday_distribution.png", dpi=200)
    plt.close()


def plot_daily_trend(daily_counts: pd.DataFrame) -> None:
    """绘制按日期统计的趋势图。"""

    configure_matplotlib()
    plt.figure(figsize=(10, 5))
    plt.plot(
        pd.to_datetime(daily_counts["date"]),
        daily_counts["count"],
        marker="o",
        linewidth=2,
        color="#8172B2",
    )
    plt.title("报警数量的日期趋势")
    plt.xlabel("日期")
    plt.ylabel("数量")
    plt.xticks(rotation=30, ha="right")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "daily_trend.png", dpi=200)
    plt.close()


def save_report_ready_summary(
    dataframe: pd.DataFrame,
    main_category_counts: pd.DataFrame,
    sub_category_counts: pd.DataFrame,
    hourly_counts: pd.DataFrame,
    weekday_counts: pd.DataFrame,
) -> None:
    """输出一份方便写实验报告的文字摘要。"""

    busiest_hour = hourly_counts.loc[hourly_counts["count"].idxmax()]
    busiest_weekday = weekday_counts.loc[weekday_counts["count"].idxmax()]

    lines = [
        "实验 1 结果摘要",
        "================",
        "",
        f"数据总量: {len(dataframe)} 条记录",
        f"时间范围: {dataframe['bjsj'].min()} 到 {dataframe['bjsj'].max()}",
        f"报警大类数量: {dataframe['bjlbmc'].nunique()}",
        f"报警细分类数量: {dataframe['bjlxmc'].nunique()}",
        "",
        f"数量最多的报警大类: {main_category_counts.iloc[0]['bjlbmc']} ({main_category_counts.iloc[0]['count']} 条)",
        f"数量最多的报警细分类: {sub_category_counts.iloc[0]['bjlxmc']} ({sub_category_counts.iloc[0]['count']} 条)",
        f"最繁忙时段: {int(busiest_hour['hour'])} 时 ({int(busiest_hour['count'])} 条)",
        f"报警最多的星期: {busiest_weekday['weekday_cn']} ({int(busiest_weekday['count'])} 条)",
        "",
        "更完整的统计见 outputs/experiment1 目录中的 CSV 与 PNG 文件。",
    ]

    (OUTPUT_DIR / "summary.txt").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    """脚本入口。"""

    ensure_output_dir()
    raw_df = load_dataset()
    cleaned_df = clean_dataset(raw_df)
    save_overview(cleaned_df)
    tables = save_tables(cleaned_df)

    plot_top_categories(tables["main_category_counts"])
    plot_top_subcategories(tables["sub_category_counts"])
    plot_hourly_distribution(tables["hourly_counts"])
    plot_weekday_distribution(tables["weekday_counts"])
    plot_daily_trend(tables["daily_counts"])
    save_report_ready_summary(
        dataframe=cleaned_df,
        main_category_counts=tables["main_category_counts"],
        sub_category_counts=tables["sub_category_counts"],
        hourly_counts=tables["hourly_counts"],
        weekday_counts=tables["weekday_counts"],
    )

    print("实验 1 已完成。结果保存在:", OUTPUT_DIR)
    print()
    print(tables["main_category_counts"].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
