# 实验数据说明

## 目录结构

```
data/
├── README.md               # 本文件
├── group1_三国/            # 实验二 第 1 组
│   ├── kg.csv              # 20 条三元组
│   └── docs.txt            # 8 段文档
├── group2_西游记/          # 实验二 第 2 组
│   ├── kg.csv
│   └── docs.txt
├── group3_python/          # 实验二 第 3 组
├── group4_课程/            # 实验二 第 4 组
└── group5_诗人/            # 实验二 第 5 组
```

## 使用方法

### 实验二

学生根据自己所在的组,将对应组的 `kg.csv` 和 `docs.txt` 复制到 `data/` 根目录:

```bash
# 例如第 1 组学生执行
cp data/group1_三国/kg.csv data/kg.csv
cp data/group1_三国/docs.txt data/docs.txt
```

或修改 Notebook 中的路径,直接读取对应组的文件:

```python
kg_df = pd.read_csv('data/group1_三国/kg.csv')
```

教师提供的内容为每组 **20 条三元组 + 8 段文档**。学生须自行补充 **20 条三元组 + 8 段文档**(从权威来源整理,并在报告中注明来源)。

### 实验一(ChnSentiCorp 中文酒店评论数据集)

本包已包含切分好的三个文件:

| 文件 | 规模 | 用途 |
|---|---|---|
| `data/full_train.csv` | 6056 条 | 训练集全集,学生按学号采样 4000 条 |
| `data/val.csv` | 1008 条 | 验证集 |
| `data/test.csv` | 701 条 | 测试集 |

数据列:`text`(评论文本)、`label`(0 = 负面,1 = 正面)。

**数据来源**:GitHub 上 SophonPlus/ChineseNlpCorpus 仓库下的 ChnSentiCorp_htl_all 公开数据集,经清洗去重后按 78% / 13% / 9% 分层切分而成。

**类别分布**:原数据集本身类别不均衡(正负比约 7:3),这是真实世界数据的常见情况。学生可在报告中讨论类别不均衡对训练的影响。

## 三元组格式说明

`kg.csv` 文件包含三列:`head, relation, tail`

示例:
```csv
head,relation,tail
关羽,字,云长
关羽,武器,青龙偃月刀
```

含义:关羽 的 字 是 云长。

## 文档格式说明

`docs.txt` 中各段落以**空行**分隔。每段建议 150-300 字。
