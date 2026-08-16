import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import matplotlib.patches as mp

for f in fm.findSystemFonts(fontpaths=["/usr/share/fonts/opentype/noto"]):
    if "NotoSansCJK" in f:
        fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans CJK JP"

def box(ax, x, y, w, h, title, sub="", fc="#eef3f7", ec="0.25", fs=10, sfs=7.8):
    ax.add_patch(mp.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08",
                                   fc=fc, ec=ec, lw=1.2))
    if sub:
        ax.text(x+w/2, y+h*0.68, title, ha="center", va="center", fontsize=fs, weight="bold")
        ax.text(x+w/2, y+h*0.30, sub, ha="center", va="center", fontsize=sfs, color="0.25")
    else:
        ax.text(x+w/2, y+h/2, title, ha="center", va="center", fontsize=fs, weight="bold")

def arr(ax, x1, y1, x2, y2, label="", dy=0.18, fs=8, color="0.15", style="-|>", ls="-"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle=style, lw=1.5, color=color, linestyle=ls))
    if label:
        ax.text((x1+x2)/2, (y1+y2)/2 + dy, label, ha="center", fontsize=fs, color=color)

# ============ 1. system architecture ============
fig, ax = plt.subplots(figsize=(8.4, 4.6)); ax.set_xlim(0, 12); ax.set_ylim(0, 7); ax.axis("off")
box(ax, 4.1, 5.3, 3.8, 1.4, "運営者（mediator）", "共有信号 w～ν(·|z) を抽選\n規則 f_i(a_i | z, w, y_i)", fc="#dbe7f0")
for i, x in enumerate((0.6, 3.4, 6.2, 9.0)):
    lbl = f"グリッド {i+1}" if i < 3 else "グリッド N"
    box(ax, x, 2.6, 2.3, 1.5, lbl, "私的: 蓄電 x_i\n公開: 発電 y_i（計量）", fc="#f5efe6")
    arr(ax, 6.0, 5.25, x+1.15, 4.15, "" if i else "私的推薦 rec_i", dy=0.35, fs=8)
    arr(ax, x+1.15, 2.55, x+1.15, 1.85, "")
box(ax, 2.2, 0.5, 7.4, 1.3, "市場・系統（集約 C ＝ 売却台数）",
    "価格インパクト 2κC/N ／ 混雑費用 γC²/N（各台へ γC²/N² 課金・予算均衡）", fc="#e9e2ee")
arr(ax, 9.9, 1.15, 11.3, 1.15, "", style="-")
ax.text(10.9, 1.55, "逸脱には\n違約金 p", ha="center", fontsize=8, color="#8a2f1d")
box(ax, 0.2, 5.5, 3.1, 1.1, "外生状態 z", "価格レジーム（低/高）\n2状態マルコフ連鎖", fc="#eeeeee")
arr(ax, 3.3, 6.05, 4.05, 6.05, "観測")
ax.text(6.0, 0.12, "運営者は z, y_i, w を観測できるが、私的な蓄電 x_i は観測できない（公開情報 mediator クラス）",
        ha="center", fontsize=8.5, style="italic", color="0.3")
fig.savefig("/home/claude/fig_system.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ============ 2. one-period sequence ============
fig, ax = plt.subplots(figsize=(8.6, 2.9)); ax.set_xlim(0, 13); ax.set_ylim(0, 4); ax.axis("off")
steps = [
    ("① 状態実現", "レジーム z と\n発電 y_i が実現"),
    ("② 信号と推薦", "w～ν(·|z) を抽選\nrec_i を私的送付"),
    ("③ 行動選択", "各グリッドが\n従う / 逸脱を選ぶ"),
    ("④ 精算", "C 確定・報酬\n課金・違約金"),
    ("⑤ 状態更新", "SELL→空\nHOLD+発電→満"),
]
for i, (t, s) in enumerate(steps):
    x = 0.3 + i*2.55
    box(ax, x, 1.2, 2.25, 1.8, t, s, fc="#eef3f7" if i % 2 == 0 else "#f5efe6", fs=10)
    if i < 4:
        arr(ax, x+2.28, 2.1, x+2.53, 2.1, "")
arr(ax, 12.4, 2.1, 12.8, 2.1, "")
ax.text(12.85, 2.1, "次期へ", fontsize=9, va="center")
ax.annotate("", xy=(1.4, 1.1), xytext=(11.6, 1.05),
            arrowprops=dict(arrowstyle="-|>", lw=1.1, color="0.4",
                            connectionstyle="arc3,rad=0.18", linestyle="--"))
fig.savefig("/home/claude/fig_period.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ============ 3. program structure (two papers, two students) ============
fig, ax = plt.subplots(figsize=(8.0, 3.6)); ax.set_xlim(0, 12); ax.set_ylim(0, 5.6); ax.axis("off")
box(ax, 0.4, 3.2, 4.9, 1.9, "論文①（修士A）", "厳密評価の方法論\n証明書・評価器・四腕分解\n閉形式・first-best・補題", fc="#dbe7f0")
box(ax, 6.7, 3.2, 4.9, 1.9, "論文②（修士B）", "証明書の下での機構設計\n異質環境・割当設計\n事前登録・三点比較", fc="#f3ddd6")
box(ax, 3.6, 0.5, 4.8, 1.5, "国内研究会（査読なし）", "評価器＋四腕分解を先行発表\nフィードバック収集", fc="#efefef")
arr(ax, 5.35, 4.15, 6.65, 4.15, "評価器を API として引き渡し", dy=0.3, fs=8.5)
arr(ax, 2.9, 3.15, 5.0, 2.05, "", ls="--")
arr(ax, 9.1, 3.15, 7.2, 2.05, "", ls="--")
ax.text(6.0, 2.45, "共同発表", ha="center", fontsize=8.5, color="0.35")
fig.savefig("/home/claude/fig_program.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ============ 4. certificate algorithm flowchart ============
fig, ax = plt.subplots(figsize=(6.4, 6.6)); ax.set_xlim(0, 8); ax.set_ylim(0, 11); ax.axis("off")
box(ax, 1.7, 9.6, 4.6, 1.05, "入力：規則 (ν, f)、グリッド数 N", fc="#efefef", fs=9.5)
box(ax, 1.1, 8.0, 5.8, 1.15, "① 全 (z,w) の leave-one-out 分布",
    "ベルヌーイ畳み込み＋前置き/後置き積：O(N²)", fc="#eef3f7", fs=9.5)
box(ax, 1.1, 6.4, 5.8, 1.15, "② 期待報酬表 ER[z,w,x,a]",
    "集約 C についての期待を DP の外で先に計算", fc="#eef3f7", fs=9.5)
box(ax, 1.1, 4.8, 5.8, 1.15, "③ 遵守価値 V(x,z) を厳密に解く",
    "グリッドあたり 4 未知数の連立一次方程式", fc="#eef3f7", fs=9.5)
box(ax, 1.1, 3.2, 5.8, 1.15, "④ 一段逸脱利得を全点走査",
    "全 (x, z, y, rec, a′)：継続価値は③の V を使う", fc="#eef3f7", fs=9.5)
box(ax, 1.7, 1.5, 4.6, 1.15, "出力：p* = max(0, 最大利得)", "一段逸脱原理により厳密な証明書", fc="#dbe7f0", fs=9.5)
for y1, y2 in [(9.55, 9.2), (7.95, 7.6), (6.35, 6.0), (4.75, 4.4), (3.15, 2.7)]:
    arr(ax, 4.0, y1, 4.0, y2, "")
ax.text(7.35, 5.4, "グリッド i\nごとに\n②〜④を\n反復", ha="center", fontsize=8.5, color="0.35")
ax.annotate("", xy=(6.95, 6.95), xytext=(6.95, 3.8),
            arrowprops=dict(arrowstyle="-|>", lw=1.1, color="0.45",
                            connectionstyle="arc3,rad=-0.35"))
ax.text(4.0, 0.85, "検証：逸脱者の完全 DP＋二分探索と 5e-5 で一致（約1000倍高速）",
        ha="center", fontsize=8.3, style="italic", color="0.3")
fig.savefig("/home/claude/fig_cert_algo.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ============ 5. evaluator data-flow ============
fig, ax = plt.subplots(figsize=(8.4, 4.4)); ax.set_xlim(0, 12.4); ax.set_ylim(0, 6.6); ax.axis("off")
box(ax, 0.3, 2.6, 2.3, 1.5, "入力", "規則 (ν, f)\nN, 環境定数", fc="#efefef")
box(ax, 3.3, 4.3, 3.4, 1.4, "畳み込み層", "loo 分布（全 i, z, w）\nprefix/suffix：O(N²)", fc="#eef3f7")
box(ax, 3.3, 0.8, 3.4, 1.4, "定常分布層", "グリッド別 (x,z) 定常\n（厚生の重み）", fc="#eef3f7")
box(ax, 7.4, 4.3, 2.5, 1.4, "ER 表", "E_C[報酬]\n(z,w,x,a) 別", fc="#eef3f7")
box(ax, 7.4, 0.8, 2.5, 1.4, "厚生 W", "期あたり平均\n（予算均衡で\n私的報酬の総和）", fc="#dbe7f0")
box(ax, 10.4, 2.6, 1.8, 1.5, "p*", "遵守価値 V\n→ 一段走査", fc="#f3ddd6")
arr(ax, 2.6, 3.7, 3.3, 4.6, ""); arr(ax, 2.6, 2.9, 3.3, 1.9, "")
arr(ax, 6.7, 5.0, 7.4, 5.0, ""); arr(ax, 8.6, 4.25, 8.6, 2.25, "")
arr(ax, 6.7, 1.5, 7.4, 1.5, ""); arr(ax, 9.9, 5.0, 10.9, 4.15, "")
ax.text(6.2, 6.25, "完全評価（W＋全 N 台の p*）が実測 N^0.99：N=128 で 17.7 秒、乱数・近似なし",
        ha="center", fontsize=8.7, style="italic", color="0.3")
fig.savefig("/home/claude/fig_evaluator.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ============ 6. first-best DP flowchart ============
fig, ax = plt.subplots(figsize=(6.6, 5.6)); ax.set_xlim(0, 8.4); ax.set_ylim(0, 9.4); ax.axis("off")
box(ax, 1.4, 8.1, 5.6, 1.0, "交換可能縮約：状態＝(z, 充電台数 m)", "2(N+1) 状態", fc="#efefef", fs=9.5)
box(ax, 1.4, 6.5, 5.6, 1.1, "発電の実現 e1 ～ Bin(N−m, P_Y)", "意思決定は e1 を見てから", fc="#eef3f7", fs=9.5)
box(ax, 1.4, 4.9, 5.6, 1.1, "行動縮約：(総売却 C, うち充電済み k_c)",
    "空は y=0 を先に売る（交換補題で弱優位）", fc="#eef3f7", fs=9.5)
box(ax, 1.4, 3.3, 5.6, 1.1, "価値反復（許容誤差で打ち切り）",
    "V(z,m) は m に単調非減少（帰納法）", fc="#eef3f7", fs=9.5)
box(ax, 1.4, 1.7, 5.6, 1.1, "貪欲方策 → (z,m) 連鎖の定常平均",
    "割引 V を厚生として報告しない（基準を揃える）", fc="#dbe7f0", fs=9.5)
for y1, y2 in [(8.05, 7.65), (6.45, 6.05), (4.85, 4.45), (3.25, 2.85)]:
    arr(ax, 4.2, y1, 4.2, y2, "")
ax.text(4.2, 1.0, "検証：縮約なしの完全 DP（N=6）と差 0.0 ／ N=8: 5.305, N=16: 10.648",
        ha="center", fontsize=8.3, style="italic", color="0.3")
fig.savefig("/home/claude/fig_fb_algo.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ============ 7. design loop (Master B) ============
fig, ax = plt.subplots(figsize=(8.2, 4.8)); ax.set_xlim(0, 12); ax.set_ylim(0, 7.2); ax.axis("off")
box(ax, 0.3, 5.4, 3.4, 1.4, "候補生成", "列挙 → 貪欲 →\n整数計画 →（最後に）学習", fc="#f5efe6")
box(ax, 4.4, 5.4, 3.2, 1.4, "高速足切り", "p_needed_local\n0.01 秒/候補", fc="#eef3f7")
box(ax, 8.3, 5.4, 3.4, 1.4, "厳密評価", "evaluate → (W, p*)\n両目的を常に対で", fc="#eef3f7")
box(ax, 8.3, 2.9, 3.4, 1.4, "三点比較", "提案 / UNI /\n辺縁一致 IND", fc="#dbe7f0")
box(ax, 4.4, 2.9, 3.2, 1.4, "機序分析", "拘束点・条件付き確率\n閉形式への挑戦", fc="#dbe7f0")
box(ax, 0.3, 2.9, 3.4, 1.4, "判定", "成功基準／棄却基準\n（事前登録で凍結済み）", fc="#f3ddd6")
box(ax, 2.9, 0.4, 6.2, 1.2, "事前登録（凍結）", "仮説 H1・腕・対照・指標・成功/棄却基準——ループの外で先に固定", fc="#efefef")
arr(ax, 3.7, 6.1, 4.4, 6.1, ""); arr(ax, 7.6, 6.1, 8.3, 6.1, "")
arr(ax, 10.0, 5.35, 10.0, 4.35, ""); arr(ax, 8.3, 3.6, 7.6, 3.6, "")
arr(ax, 4.4, 3.6, 3.7, 3.6, "")
arr(ax, 2.0, 4.35, 2.0, 5.35, "改良して再挑戦", dy=0.0, fs=8)
arr(ax, 6.0, 1.65, 6.0, 2.85, "", ls="--")
fig.savefig("/home/claude/fig_design_loop.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ============ 8. three-point controls ============
fig, ax = plt.subplots(figsize=(8.0, 3.8)); ax.set_xlim(0, 12); ax.set_ylim(0, 5.6); ax.axis("off")
box(ax, 4.3, 3.9, 3.4, 1.4, "提案方式", "属性で重み付けた\nサイズ k 抽選（Var(C)=0）", fc="#f3ddd6")
box(ax, 0.5, 0.9, 3.4, 1.5, "UNI（集約一致）", "属性無視の一様 k 抽選\n期待濃度と Var(C)=0 を共有", fc="#dbe7f0")
box(ax, 8.1, 0.9, 3.4, 1.5, "IND（グリッド別一致）", "各台の売却確率を提案と\n同じにした独立乱択", fc="#dbe7f0")
arr(ax, 4.9, 3.85, 2.6, 2.45, "差＝割当の偏り\n＋相関", dy=0.25, fs=8.5)
arr(ax, 7.1, 3.85, 9.4, 2.45, "差＝相関のみ", dy=0.25, fs=8.5)
arr(ax, 3.95, 1.65, 8.05, 1.65, "差し引き＝偏り単独の寄与", dy=0.28, fs=8.5, style="<|-|>")
ax.text(6.0, 0.15, "共通編の lattice と同じ発想を異質性の軸で再利用する。Var(C) は三腕とも揃える（分散チャネルの混入防止）",
        ha="center", fontsize=8.3, style="italic", color="0.3")
fig.savefig("/home/claude/fig_controls.png", dpi=170, bbox_inches="tight"); plt.close(fig)

print("all figures saved")
