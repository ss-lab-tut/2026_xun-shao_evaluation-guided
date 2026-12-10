# 既往研究との照合
対象は、申告と行動を分ける理論、事前分布に頑健な実装、DRの申告と精算、再エネ群の収益分配、多項式制約の証明法。英語の公開検索で、下記の概念の組を検索し、出版社・著者・大学の原典を優先した。制度の説明だけの資料、同一論文の別版を比較対象から除いた。対象分野をまたぐスコーピング調査であり、全データベースの網羅性や世界初を保証しない。

|検索概念|比較対象|本研究の位置づけ|
|---|---|---|
|Sequential screening, refund contracts|[Courty & Li (2000)](https://doi.org/10.1111/1467-937X.00150)|先に契約を選び後で行動する構造は既知。今回、先に固定するのは家庭の費用申告で、後から判明するのは地域の不足状態。|
|Private decisions, generalized principal-agent|[Myerson (1982)](https://doi.org/10.1016/0304-4068(82)90006-4)|虚偽申告と後続行動の組合せを評価する理論を踏まえる。|
|Robust implementation, interim, budget balance|[Bergemann & Morris (2005)](https://doi.org/10.1111/j.1468-0262.2005.00638.x)|広いタイプ空間での事後実装と中間実装の同等性を扱い、予算制約が結果を変え得る。今回は独立二値タイプの限定した事前分布族について、守れる厚生を計算する。|
|Distributionally robust mechanism design, ambiguous priors|[Koçyiğit et al.](https://orbilu.uni.lu/bitstream/10993/44669/1/5968.pdf)|分布集合を置いたメカニズム最適化に先例がある。今回の連続範囲は誘因制約に課し、主目的は基準環境の厚生。|
|Demand response, reliability, private costs, penalties|[Ma et al. (2016)](https://ijcai.org/Abstract/16/057)|信頼性・費用の申告、選定、給電を促す支払いを扱う。未応答への罰金も使う点が異なる。|
|Outcome-contingent mechanisms, uncertain demand response|[Mechanism Design for Reliability in Demand Response with Uncertainty (2017)](https://nali.seas.harvard.edu/sites/g/files/omnuum4261/files/nali/files/2017acc_mechanism_design_for_reliability_in_demand_response_with_uncertainty.pdf)|二段階の選定と成果連動支払、私的費用、参加・申告誘因を同時に扱う有力な比較先。本文は費用タイプの分布を公知と置く。|
|Two-stage DR, truthful reporting, day-ahead|[Satchidanandan et al. (2022)](https://doi.org/10.1109/LCSYS.2022.3186654)|前日・当日の申告に応じた精算。第2段階の逸脱に罰則を使う。|
|Renewable aggregation, statistically robust payment sharing|[A Statistically Robust Payment Sharing Mechanism (2013)](https://skoge.folk.ntnu.no/prost/proceedings/ecc-2013/data/papers/0642.pdf)|市場入金がランダムで、構成員の確率モデルが異なっても分配できる点に重なりがある。主眼は群に加入する利益。|
|Incentive compatible profit allocation, renewable aggregation|[An Incentive-Compatible Profit Allocation Mechanism for Renewable Energy Aggregation](https://hoseinkh.github.io/files/An-Incentive-Compatible-Profit-Allocation-Mechanism-for-Renewable-Energy-Aggregation.pdf)|予測情報の正直な申告と群の利益配分を同時に扱う。今回の申告対象は給電努力の費用で、虚偽の後の依頼の選り好みも含む。|
|Bernstein polynomial, positivity, linear optimization|[Linear Optimization of Polynomial Rational Functions (2020)](https://www.mdpi.com/2227-7390/8/2/283)|係数から区間全体を保証する技法自体は既知。今回の用途は他戸の構成で平均した逸脱利得の証明。|

原稿で守れる貢献は、発動ごとに市場入金の範囲内で給電成功戸だけに支払う制約の下で、申告時点・依頼・分配を結び、高費用割合と同時失敗の不確かさをどこまで許すかによって得られる厚生を、実行可能解と上界で数量化したこと。既往手法への一般的な優越や実市場規程との完全な一致は主張しない。
