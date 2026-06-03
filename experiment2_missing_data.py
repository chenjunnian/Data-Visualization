#!/usr/bin/env python3
"""实验 2: 比较不同缺失值填补方法对 Iris 分类任务的影响。

这个脚本严格按照指导书的主线来组织:
1. 读取完整的 Iris 数据集。
2. 划分训练集和测试集。
3. 只在训练集上人工制造缺失值。
4. 分别使用多种方法填补缺失值。
5. 用同一个下游分类模型评估填补后的训练集是否仍然有用。

代码里保留了大量解释性注释，目标是让刚接触机器学习实验的同学
也能顺着注释看懂每一步在做什么、为什么这样做。
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.datasets import load_iris
from sklearn.experimental import enable_iterative_imputer  # noqa: F401
from sklearn.impute import IterativeImputer, SimpleImputer
from sklearn.linear_model import BayesianRidge, LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


# 统一的随机种子，确保每次运行得到相同结果，便于复现实验。
RANDOM_SEED = 42

# 实验要求里的三种缺失率。
MISSING_RATES = [0.2, 0.4, 0.6]

# 输出目录。所有图表、表格、文字说明都会写到这里。
OUTPUT_DIR = Path("outputs/experiment2")


@dataclass
class ExperimentResult:
    """用一个结构体保存单次实验结果，方便后续转成表格。"""

    missing_rate: float
    method: str
    rmse_on_missing_cells: float
    precision_macro: float
    recall_macro: float
    f1_macro: float
    normalized_f1: float


def configure_matplotlib() -> None:
    """配置中文字体，避免图里中文标题显示成方块。"""

    plt.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def ensure_output_dir() -> None:
    """如果输出目录不存在，就先创建出来。"""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_dataset() -> tuple[np.ndarray, np.ndarray, list[str], list[str]]:
    """加载 Iris 数据集并返回特征、标签和列名信息。"""

    iris = load_iris()
    features = iris.data.astype(float)
    labels = iris.target.astype(int)
    feature_names = list(iris.feature_names)
    class_names = list(iris.target_names)
    return features, labels, feature_names, class_names


def split_dataset(
    features: np.ndarray, labels: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """按 7:3 划分训练集和测试集，并保持类别比例稳定。"""

    return train_test_split(
        features,
        labels,
        test_size=0.3,
        random_state=RANDOM_SEED,
        stratify=labels,
    )


def create_missing_version(
    clean_train: np.ndarray, missing_rate: float, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """在训练集上按指定缺失率随机制造缺失值。

    返回两个对象:
    1. 带 NaN 的训练集副本
    2. 一个布尔掩码，True 表示该位置是我们人工抹掉的值

    这样后面就能知道:
    - 哪些位置需要填补
    - 这些位置原来的真值是什么
    """

    missing_mask = rng.random(clean_train.shape) < missing_rate
    missing_train = clean_train.copy()
    missing_train[missing_mask] = np.nan
    return missing_train, missing_mask


def mean_impute(missing_train: np.ndarray) -> np.ndarray:
    """均值填补法: 用每一列的平均值补上缺失值。"""

    imputer = SimpleImputer(strategy="mean")
    return imputer.fit_transform(missing_train)


def iterative_bayesian_impute(missing_train: np.ndarray) -> np.ndarray:
    """经典统计填补法: 使用 BayesianRidge 的迭代填补。

    直观理解:
    - 先用其他列去预测当前列
    - 每一列轮流这样做
    - 反复迭代，直到填补结果稳定
    """

    imputer = IterativeImputer(
        estimator=BayesianRidge(),
        random_state=RANDOM_SEED,
        max_iter=25,
        sample_posterior=False,
    )
    return imputer.fit_transform(missing_train)


def tanh_derivative(activated_value: np.ndarray) -> np.ndarray:
    """tanh 激活函数的导数。

    这里传入的是 tanh(x) 的结果，而不是 x 本身。
    因为 tanh'(x) = 1 - tanh(x)^2
    """

    return 1.0 - activated_value**2


def autoencoder_impute(
    missing_train: np.ndarray,
    epochs: int = 2500,
    learning_rate: float = 0.01,
) -> np.ndarray:
    """基于简单自编码器的缺失值填补。

    说明:
    - 这里没有依赖深度学习框架，而是用 numpy 手写了一个很小的自编码器。
    - 目的不是追求工业级性能，而是满足实验里“基于深度学习的填补方法”要求，
      同时让代码逻辑尽量透明，便于初学者阅读。
    - 训练时只在“原本非缺失的位置”计算损失，这样网络学到的是如何根据
      其它可见特征重建当前样本。
    """

    # observed_mask 为 True 表示这个位置本来有值，不是缺失。
    observed_mask = ~np.isnan(missing_train)

    # 神经网络不能直接吃 NaN，所以先用均值做一次初始填补。
    initial_fill = mean_impute(missing_train)

    # 深度学习模型对不同量纲比较敏感，先做标准化更容易训练。
    scaler = StandardScaler()
    scaled_input = scaler.fit_transform(initial_fill)

    # 下面开始定义一个对称的自编码器:
    # 4 维输入 -> 12 -> 6 -> 12 -> 4 输出
    # 结构虽然小，但已经具备“编码 -> 压缩 -> 重建”的过程。
    rng = np.random.default_rng(RANDOM_SEED)
    input_dim = scaled_input.shape[1]
    hidden_dim_1 = 12
    hidden_dim_2 = 6

    # 小随机数初始化权重，避免所有神经元一开始完全一样。
    w1 = rng.normal(0, 0.1, size=(input_dim, hidden_dim_1))
    b1 = np.zeros((1, hidden_dim_1))
    w2 = rng.normal(0, 0.1, size=(hidden_dim_1, hidden_dim_2))
    b2 = np.zeros((1, hidden_dim_2))
    w3 = rng.normal(0, 0.1, size=(hidden_dim_2, hidden_dim_1))
    b3 = np.zeros((1, hidden_dim_1))
    w4 = rng.normal(0, 0.1, size=(hidden_dim_1, input_dim))
    b4 = np.zeros((1, input_dim))

    # 为了避免 bool 在乘法中语义不够直观，这里转成 0/1 浮点数。
    observed_float = observed_mask.astype(float)
    observed_count = observed_float.sum()

    # 如果某次极端情况下所有值都缺失，直接退回均值填补。
    if observed_count == 0:
        return initial_fill

    for _ in range(epochs):
        # 前向传播: 输入一路经过多层变换，最后输出重建结果。
        z1 = scaled_input @ w1 + b1
        a1 = np.tanh(z1)
        z2 = a1 @ w2 + b2
        a2 = np.tanh(z2)
        z3 = a2 @ w3 + b3
        a3 = np.tanh(z3)
        reconstruction = a3 @ w4 + b4

        # 只在观测到的单元格上计算误差。
        error = (reconstruction - scaled_input) * observed_float
        grad_output = (2.0 / observed_count) * error

        # 下面是标准的反向传播，作用是根据误差更新每一层参数。
        grad_w4 = a3.T @ grad_output
        grad_b4 = grad_output.sum(axis=0, keepdims=True)

        grad_a3 = grad_output @ w4.T
        grad_z3 = grad_a3 * tanh_derivative(a3)
        grad_w3 = a2.T @ grad_z3
        grad_b3 = grad_z3.sum(axis=0, keepdims=True)

        grad_a2 = grad_z3 @ w3.T
        grad_z2 = grad_a2 * tanh_derivative(a2)
        grad_w2 = a1.T @ grad_z2
        grad_b2 = grad_z2.sum(axis=0, keepdims=True)

        grad_a1 = grad_z2 @ w2.T
        grad_z1 = grad_a1 * tanh_derivative(a1)
        grad_w1 = scaled_input.T @ grad_z1
        grad_b1 = grad_z1.sum(axis=0, keepdims=True)

        w4 -= learning_rate * grad_w4
        b4 -= learning_rate * grad_b4
        w3 -= learning_rate * grad_w3
        b3 -= learning_rate * grad_b3
        w2 -= learning_rate * grad_w2
        b2 -= learning_rate * grad_b2
        w1 -= learning_rate * grad_w1
        b1 -= learning_rate * grad_b1

    # 用训练完成的网络再做一次前向传播，得到最终重建结果。
    a1 = np.tanh(scaled_input @ w1 + b1)
    a2 = np.tanh(a1 @ w2 + b2)
    a3 = np.tanh(a2 @ w3 + b3)
    reconstruction = a3 @ w4 + b4

    # 已观测的位置保持原值，只有缺失位置才拿网络输出去补。
    completed_scaled = np.where(observed_mask, scaled_input, reconstruction)
    completed = scaler.inverse_transform(completed_scaled)
    return completed


def calculate_rmse(
    imputed_train: np.ndarray, clean_train: np.ndarray, missing_mask: np.ndarray
) -> float:
    """只在“被人工抹掉”的位置上计算 RMSE。"""

    diff = imputed_train[missing_mask] - clean_train[missing_mask]
    return float(np.sqrt(np.mean(diff**2)))


def build_classifier() -> Pipeline:
    """构造统一的下游分类器。

    为什么用 Pipeline:
    - 先标准化
    - 再训练逻辑回归
    - 这样可以把预处理和模型绑在一起，避免忘记对测试集做同样处理
    """

    return Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "classifier",
                LogisticRegression(
                    max_iter=500,
                    random_state=RANDOM_SEED,
                ),
            ),
        ]
    )


def evaluate_classifier(
    train_features: np.ndarray,
    train_labels: np.ndarray,
    test_features: np.ndarray,
    test_labels: np.ndarray,
) -> dict[str, float]:
    """训练下游分类模型，并返回 macro precision / recall / F1。"""

    classifier = build_classifier()
    classifier.fit(train_features, train_labels)
    predictions = classifier.predict(test_features)

    precision = precision_score(
        test_labels,
        predictions,
        average="macro",
        zero_division=0,
    )
    recall = recall_score(
        test_labels,
        predictions,
        average="macro",
        zero_division=0,
    )
    f1 = f1_score(
        test_labels,
        predictions,
        average="macro",
        zero_division=0,
    )

    return {
        "precision_macro": float(precision),
        "recall_macro": float(recall),
        "f1_macro": float(f1),
    }


def calculate_normalized_f1(
    cured_precision: float,
    cured_recall: float,
    baseline_precision: float,
    baseline_recall: float,
) -> float:
    """按指导书中的公式计算归一化 nF1。

    公式本质是在比较:
    - 填补后模型的 precision × recall
    - 相对原始完整训练集模型的变化幅度
    """

    epsilon = 1e-12
    numerator = cured_precision * cured_recall
    denominator = max(baseline_precision * baseline_recall, epsilon)
    balance_term = (baseline_precision + baseline_recall) / max(
        cured_precision + cured_recall,
        epsilon,
    )
    return float((numerator / denominator) * balance_term)


def save_dataset_snapshot(
    train_features: np.ndarray,
    test_features: np.ndarray,
    train_labels: np.ndarray,
    test_labels: np.ndarray,
    feature_names: list[str],
    class_names: list[str],
) -> None:
    """保存一份数据概览，方便写实验报告时直接引用。"""

    summary = {
        "feature_names": feature_names,
        "class_names": class_names,
        "train_shape": list(train_features.shape),
        "test_shape": list(test_features.shape),
        "train_label_distribution": {
            class_names[index]: int((train_labels == index).sum())
            for index in range(len(class_names))
        },
        "test_label_distribution": {
            class_names[index]: int((test_labels == index).sum())
            for index in range(len(class_names))
        },
    }
    (OUTPUT_DIR / "dataset_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def save_baseline_metrics(metrics: dict[str, float]) -> None:
    """把完整训练集训练出的基线结果单独存起来。"""

    (OUTPUT_DIR / "baseline_metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def plot_metric_lines(results_df: pd.DataFrame) -> None:
    """为三项关键指标分别画折线图。"""

    configure_matplotlib()

    plots = [
        ("rmse_on_missing_cells", "填补误差 RMSE", "rmse_comparison.png"),
        ("f1_macro", "下游分类 F1", "f1_comparison.png"),
        ("normalized_f1", "归一化下游性能 nF1", "nf1_comparison.png"),
    ]

    for metric_name, title, filename in plots:
        plt.figure(figsize=(8, 5))
        for method in results_df["method"].unique():
            method_df = results_df[results_df["method"] == method].sort_values(
                "missing_rate"
            )
            plt.plot(
                method_df["missing_rate"] * 100,
                method_df[metric_name],
                marker="o",
                linewidth=2,
                label=method,
            )
        plt.xlabel("缺失率 (%)")
        plt.ylabel(metric_name)
        plt.title(title)
        plt.grid(alpha=0.3)
        plt.legend()
        plt.tight_layout()
        plt.savefig(OUTPUT_DIR / filename, dpi=200)
        plt.close()


def save_report_ready_summary(
    baseline_metrics: dict[str, float], results_df: pd.DataFrame
) -> None:
    """输出一份适合直接拷贝到实验报告里的文字摘要。"""

    best_f1_row = results_df.loc[results_df["f1_macro"].idxmax()]
    best_nf1_row = results_df.loc[results_df["normalized_f1"].idxmax()]
    lowest_rmse_row = results_df.loc[results_df["rmse_on_missing_cells"].idxmin()]

    lines = [
        "实验 2 结果摘要",
        "================",
        "",
        f"基线模型 Precision(macro): {baseline_metrics['precision_macro']:.4f}",
        f"基线模型 Recall(macro): {baseline_metrics['recall_macro']:.4f}",
        f"基线模型 F1(macro): {baseline_metrics['f1_macro']:.4f}",
        "",
        "最优结果概览:",
        (
            f"- 最高 F1 来自 {best_f1_row['method']} "
            f"(缺失率 {best_f1_row['missing_rate']:.0%})，"
            f"F1 = {best_f1_row['f1_macro']:.4f}"
        ),
        (
            f"- 最高 nF1 来自 {best_nf1_row['method']} "
            f"(缺失率 {best_nf1_row['missing_rate']:.0%})，"
            f"nF1 = {best_nf1_row['normalized_f1']:.4f}"
        ),
        (
            f"- 最低 RMSE 来自 {lowest_rmse_row['method']} "
            f"(缺失率 {lowest_rmse_row['missing_rate']:.0%})，"
            f"RMSE = {lowest_rmse_row['rmse_on_missing_cells']:.4f}"
        ),
        "",
        "完整结果详见 experiment2_results.csv。",
    ]

    (OUTPUT_DIR / "summary.txt").write_text("\n".join(lines), encoding="utf-8")


def run_experiment() -> pd.DataFrame:
    """真正执行整个实验流程。"""

    ensure_output_dir()
    features, labels, feature_names, class_names = load_dataset()
    x_train, x_test, y_train, y_test = split_dataset(features, labels)

    save_dataset_snapshot(
        train_features=x_train,
        test_features=x_test,
        train_labels=y_train,
        test_labels=y_test,
        feature_names=feature_names,
        class_names=class_names,
    )

    # 先在完整训练集上训练一个基线模型，后面所有比较都以它为参照。
    baseline_metrics = evaluate_classifier(x_train, y_train, x_test, y_test)
    save_baseline_metrics(baseline_metrics)

    # 把不同填补方法放进字典，后面就可以统一循环。
    imputation_methods = {
        "mean": mean_impute,
        "iterative_bayesian": iterative_bayesian_impute,
        "autoencoder": autoencoder_impute,
    }

    results: list[ExperimentResult] = []
    rng = np.random.default_rng(RANDOM_SEED)

    for missing_rate in MISSING_RATES:
        missing_train, missing_mask = create_missing_version(x_train, missing_rate, rng)

        for method_name, imputation_function in imputation_methods.items():
            imputed_train = imputation_function(missing_train)
            rmse_value = calculate_rmse(imputed_train, x_train, missing_mask)
            metrics = evaluate_classifier(imputed_train, y_train, x_test, y_test)
            normalized_f1 = calculate_normalized_f1(
                cured_precision=metrics["precision_macro"],
                cured_recall=metrics["recall_macro"],
                baseline_precision=baseline_metrics["precision_macro"],
                baseline_recall=baseline_metrics["recall_macro"],
            )

            results.append(
                ExperimentResult(
                    missing_rate=missing_rate,
                    method=method_name,
                    rmse_on_missing_cells=rmse_value,
                    precision_macro=metrics["precision_macro"],
                    recall_macro=metrics["recall_macro"],
                    f1_macro=metrics["f1_macro"],
                    normalized_f1=normalized_f1,
                )
            )

    results_df = pd.DataFrame([result.__dict__ for result in results])
    results_df = results_df.sort_values(["missing_rate", "method"]).reset_index(
        drop=True
    )

    results_df.to_csv(OUTPUT_DIR / "experiment2_results.csv", index=False, encoding="utf-8-sig")
    plot_metric_lines(results_df)
    save_report_ready_summary(baseline_metrics, results_df)
    return results_df


def main() -> None:
    """脚本入口。"""

    results_df = run_experiment()
    print("实验 2 已完成。结果保存在:", OUTPUT_DIR)
    print()
    print(results_df.to_string(index=False))


if __name__ == "__main__":
    main()
