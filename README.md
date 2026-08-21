# Python制御系アプリ演習

仮想温度センサーとヒーターを用いた室温制御システムの演習です。実際のセンサーや
計測器は使用せず、Pythonプログラム内で室温変化を再現します。

## 授業時間

50分 × 6回

## セットアップ手順（Windows + PyCharm）

### 1. GitHubからクローンする

1. PyCharmを起動し、開始画面で **「Get from VCS」**（既にプロジェクトを開いている
   場合は、メニューの `File → New → Project from Version Control...`）を選択する。
2. 「URL」欄に、講師から指示されたリポジトリのURLを入力する。

   ```
   https://github.com/<組織名またはユーザー名>/room-temperature-control.git
   ```

3. 保存先フォルダを確認し、「Clone」をクリックする。
4. クローンが完了すると、PyCharmが自動的にこのプロジェクトを開く。

### 2. Python環境を準備する

1. `File → Settings → Project: room-temperature-control → Python Interpreter` を開く。
2. 歯車アイコン（Add Interpreter）→「Add Local Interpreter」→「Virtualenv Environment」
   →「New」を選び、「OK」をクリックする（PyCharmが自動でvenvを作成する）。
3. PyCharm下部の「Terminal」タブを開き、次のコマンドを実行してライブラリを
   インストールする。

   ```bash
   pip install -r requirements.txt
   ```

### 3. 動作確認

次のファイルを実行し、室温とヒーターの表示が流れれば準備完了です。

```bash
python 01_onoff_control.py
```

## ファイル構成

### 共通モジュール

- `room_simulator.py`
  - 仮想の部屋（室温・仮想センサー・外気温）をまとめたモジュール。第1回で学ぶ
    「目標温度→制御プログラム←現在温度、ヒーター→室温が変化」という基本構成の
    うち「室温が変化する」部分をこのファイルに集約している。
  - 01〜06・04b・04cはすべてこのモジュールをimportして使う。受講生はこのファイル
    の中身を書き換える必要はなく、常に「ヒーターをどう操作するか」という制御
    ロジックの実装だけに集中できる。

### 本編（各回で使用）

1. `01_onoff_control.py`
   - 単純なON/OFF制御
2. `02_hysteresis_control.py`
   - ヒステリシス制御
3. `03_p_control.py`
   - P制御
4. `04_pid_control.py`
   - PID制御（アンチワインドアップ対応）
5. `05_sensor_fault_and_log.py`
   - センサー異常、安全停止、CSVログ
6. `06_gui_pid_simulator.py`
   - TkinterによるPID制御シミュレーター（アンチワインドアップ対応、最終課題のベース）

### 発展演習（任意・宿題向け、matplotlibを使用）

7. `04b_pid_comparison_plot.py`
   - P・PI・PID・極端な設定を同一条件でシミュレーションし、室温の推移を1つのグラフで比較する
8. `04c_disturbance_experiment.py`
   - 外気温が一時的に下がる場面（ドアが開いた想定）を再現し、PID制御の外乱への応答をグラフで観察する

matplotlibが未インストールの場合は次のコマンドを実行する。

```bash
pip install matplotlib
```

## 実行方法

```bash
python 01_onoff_control.py
```

GUI版は次のコマンドで実行する。

```bash
python 06_gui_pid_simulator.py
```

発展演習（グラフ表示）は次のコマンドで実行する。

```bash
python 04b_pid_comparison_plot.py
python 04c_disturbance_experiment.py
```

## 学習目標

- センサー、制御装置、アクチュエーターの関係を説明できる
- ON/OFF制御とヒステリシス制御の違いを説明できる
- 偏差と操作量の関係を理解する
- P、I、Dの役割を大まかに説明できる
- 積分ワインドアップの問題と対策（アンチワインドアップ）を理解する
- センサー異常時に安全側へ停止させる
- 制御状態をCSVに記録できる
- GUIから目標値とPIDゲインを変更できる
- （発展）フィードバック制御の外乱に対する頑健性を観察できる

## 表記について

各サンプルの実行ログでは経過時間を「秒」ではなく「ステップ」と表記している。
`time.sleep()`は画面表示のペースを整えるためだけの値であり、実際の経過時間とは
対応していないため、誤解を避けるためにこの表記としている。

## 最終課題について

最終課題はTkinterを用いたGUIアプリケーションとして実装する（詳細はシナリオ資料の
「8. 最終課題」を参照）。室温のシミュレーションにはroom_simulator.py（RoomSimulator）
をそのまま再利用してよい。

## 講師の方へ

TEMPer（USB温度センサー）を使った実演デモは、本リポジトリには含まれていません。
別リポジトリ（room-temperature-control-instructor）で管理しています。
