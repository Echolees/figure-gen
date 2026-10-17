# figure-gen

一套"固定风格"的科研配图 Codex 技能。所有图共用同一套几何、配色、字号与导出规范，
换图型（柱状 / 箱线 / 散点 / 热图 / 富集点图 / 森林图 / 生存曲线 / 相关矩阵 / 堆叠组成）时风格不漂移；
每张图导出前自动跑校验器，不通过就直接报错。

> 成品预览：`skills/figure-gen/assets/previews/`（19 张单图 + 1 张总览，仅作文件引用，不在本页内嵌图片）。

## 安装

### 方式 1 · Codex 技能安装器（推荐）

```
$skill-installer   →  install from another repo
repo: Echolees/figure-gen
path: skills/figure-gen
```

安装后会落在 `$CODEX_HOME/skills/figure-gen`（默认 `~/.codex/skills/figure-gen`），**下一轮对话生效**。

### 方式 2 · 直接 clone 到技能目录

```powershell
git clone https://github.com/Echolees/figure-gen.git "$env:USERPROFILE\.codex\skills\figure-gen"
```

注意：**目标目录名必须是 `figure-gen`**（技能名要求全小写；仓库名 `figure-gen` 只是显示名）。

### 方式 3 · 下载 zip

下载仓库 → 把 `skills/figure-gen` 整个文件夹复制到 `~/.codex/skills/` 下，重命名为 `figure-gen`。

## 目录结构

```
figure-gen/
├── README.md
├── LICENSE
└── skills/figure-gen/                     ← 技能本体（复制这一层即可安装）
    ├── SKILL.md                       ← 规则正文（模型读这个）
    ├── agents/openai.yaml             ← UI 元数据（自动调用已开启）
    ├── references/
    │   ├── svg_spec.md                ← 执行标准：画布/配色/几何/排版规则
    │   └── style_reference.md         ← 参考图测量记录与图型迁移规则
    ├── assets/
    │   ├── figure_gen_palette.py          ← 唯一真源：颜色 + 几何常量
    │   ├── figure_gen_template.py         ← 绘图辅助函数（含校验自检）
    │   ├── figure_gen_style.mplstyle      ← 0.5 pt 描边 / 8–10 pt 字号的 rcParams
    │   ├── examples/                  ← 19 个可运行模板 + make_previews.py
    │   └── previews/                  ← 19 张单图预览 + 总览
    └── scripts/svg_style.py           ← SVG 校验/修复器（描边、字号、画布、字体、位图）
```

## 固定规范（摘要）

| 项目 | 值 |
|---|---|
| 描边 / 线宽 | **0.5 pt**（轴线、刻度、柱边、误差棒、虚线、图例框、单元格轮廓） |
| 字号 | **8 pt / 10 pt** Arial（刻度/图例/注释 8，轴标题/关键标注 10），上下标 0.7× |
| 画布 | 单面板 **65 × 65 mm** 优先；放不下时**保一边 65 mm**、按内容延伸并保持紧凑 |
| 柱几何 | 柱宽 **4.5 mm**、柱/组间隔 **1.5 mm**、组内 0.7 mm、轴端留白 1.5 mm（槽宽 6.0 mm）；**箱线图的箱体用同一组常量**，画布宽度随内容反推 |
| 横条 | 厚 4.5 mm、节距 6.0 mm |
| 散点 | 低饱和淡色填充 + **中间调 0.25 pt 点描边**；密集散点允许 alpha 0.45–0.85；少点 16 / 显著 10 / 背景 4 pt² |
| 点图 | 点面积 12–50 pt²（按 Count 映射）+ 3 档尺寸图例 |
| 热图 | 蓝-白-第二色发散色带（取自散点描边色）、**色域随数据自适应**（±1.5 默认，\|z\|₉₈<1.25 时收紧）、**无单元格分隔线**、样品名在下、无色条标注、水平色条紧贴矩阵 |
| 显著性 | **横线跨"算 p 值的那两根柱"**、标签居中、星号离线固定 0.5 mm、无短竖线；误差棒画在散点之上 |
| 面板字母 | **一律不加**（a/b/c 全部去掉） |
| 轴骨架 | 三选一：L 形（柱/箱/线）、方框（散点/相关）、无框+灰基线（排行横条） |
| 导出 | **SVG**（成品尺寸 1:1），另出 600 dpi PNG 预览；禁止内嵌位图 |

完整规则见 [`skills/figure-gen/references/svg_spec.md`](skills/figure-gen/references/svg_spec.md)。

## 19 个模板

| 模板 | 画布 | 内容 |
|---|---|---|
| `ex1_scatter_panels.py` | 130 × 130 | PCA + 火山 + MA（上二下一居中） |
| `ex2_heatmap.py` | 65 × 130 | z-score 热图（含样品色条与底部等宽色条） |
| `ex3_dotplot.py` | 130 × 195 | 富集点图三联竖排 + 尺寸图例 |
| `ex4_multipanel_qc.py` | 130 × 130 | 柱 + 箱线 + 折线混合面板 |
| `ex5_boxplot_jitter.py` | 65 × 65 | 箱线 + 抖动散点 |
| `ex6_line_ci_band.py` | 65 × 65 | 时间序列 + 95 % CI 带 |
| `ex7_forest_plot.py` | 100 × 65 | 森林图（效应量 + CI + 数值列） |
| `ex8_survival_km.py` | 65 × 65 | KM 生存曲线 + 三线风险表 |
| `ex9_correlation_matrix.py` | 65 × 65 | Spearman 相关矩阵 |
| `ex10_stacked_composition.py` | 34.5 × 65 | 堆叠组成柱 |
| `ex11_bar_vs_control.py` | 38.5 × 65 | 单系列柱：各处理 vs 对照（星号横线） |
| `ex12_bar_pairwise.py` | 40.5 × 65 | 单系列柱：成对比较 |
| `ex13_bar_ranked.py` | 56 × 65 | 排行横条 + 星号列 |
| `ex14_ranked_significance_outline.py` | 75 × 82 | 排行条：填充 = 方向、描边 = 显著性（黑/灰边） |
| `ex15_direction_counts.py` | 71.5 × 59.5 | 堆叠方向计数条 + 条形外侧的 `A/B/n.s.` 紧凑标签 |
| `ex16_bar_grid.py` | 238 × 227 | 条形小多图网格（柱厚恒定 4.5 mm、列数自动选择） |
| `ex17_box_grid.py` | 110 × 123 | 箱线小多图网格（箱宽 = 柱宽 4.5 mm） |
| `ex18_caption_and_key.py` | 68 × 61 | 自解释图：色键放数据空角 + 底部图注 |
| `ex19_grouped_bar_rules.py` | 66 × 65 | 分组柱 + 组内两两比较（净空含抖动散点、星号按墨迹贴线） |

运行任意模板（需 matplotlib）：

```powershell
cd skills/figure-gen/assets/examples
python ex11_bar_vs_control.py     # 输出 <name>.svg + <name>.png，并自动跑校验器
```

## 校验器

```powershell
python skills/figure-gen/scripts/svg_style.py check figure.svg            # 体检
python skills/figure-gen/scripts/svg_style.py fix   figure.svg --out fixed.svg
python skills/figure-gen/scripts/svg_style.py check figure.svg --allow-opacity   # 密集散点
```

它会解析 SVG（含 CSS 规则与 `font:` 简写），按 `viewBox ÷ width` 把用户单位换算成 pt，
因此能识破"被拉伸过的 SVG"，并检查描边宽度、字号、字体、画布尺寸、内嵌位图与透明度。

## License

MIT，见 [LICENSE](LICENSE)。
