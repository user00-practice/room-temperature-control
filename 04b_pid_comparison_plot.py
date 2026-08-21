"""
【任意演習】P・PI・PID・極端な設定を同じ条件で動かし、室温の推移を
1つのグラフに重ねて比較する。

シナリオ第4回で使う04_pid_control.pyのPIDControllerと同じロジック
（アンチワインドアップ入り）を使用する。数値の一覧だけでは分かりにくい
オーバーシュートや整定時間の違いを、グラフで視覚的に確認することが目的。

実行方法：
    python 04b_pid_comparison_plot.py

matplotlibがインストールされていない場合は
    pip install matplotlib
を実行すること。
"""

import logging
from dataclasses import dataclass

import matplotlib.font_manager as fm
import matplotlib.pyplot as plt

from room_simulator import RoomSimulator

# インストールされているフォントの中から、日本語が表示できるものを実際に探して
# 1つだけ選ぶ。存在しないフォント名をrcParamsにそのまま並べると、matplotlibが
# 文字を描画するたびに「見つからない」という警告（findfont: Font family ... not
# found.）を大量に出力するため、それを避けるための処理。
_JAPANESE_FONT_CANDIDATES = [
    "IPAexGothic", "Noto Sans CJK JP", "Yu Gothic", "Meiryo", "MS Gothic", "Hiragino Sans",
]
_installed_font_names = {f.name for f in fm.fontManager.ttflist}
for _font_name in _JAPANESE_FONT_CANDIDATES:
    if _font_name in _installed_font_names:
        plt.rcParams["font.family"] = _font_name
        break
else:
    print(
        "警告: 日本語フォントが見つからなかったため、グラフ内の日本語が文字化け"
        "（□）することがあります。日本語フォント（例: IPAexGothic）をインストール"
        "すると解消します。"
    )

# 上記の対策をしても稀に警告が出ることがあるため、念のためfindfont関連の警告
# 自体も抑制しておく（グラフの内容には影響しない）。
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

TARGET_TEMPERATURE = 25.0
INITIAL_TEMPERATURE = 18.0
OUTSIDE_TEMPERATURE = 15.0
SIMULATION_STEPS = 150
DT = 1.0

# room_simulator.pyの既定値（heater_gain=0.01）のままでは、P・PI・PID・極端な
# 設定のどれもほぼ同じ滑らかな曲線になってしまい、オーバーシュートや整定時間
# の違いがグラフ上でほとんど見分けられない。04_pid_control.pyと同じ理由で
# ヒーターの効きを強めに設定している。room_simulator.py自体は変更していない。
HEATER_GAIN = 0.05

# 表13と同じ組み合わせ（Pのみ／PI／PID／極端な設定）
EXPERIMENTS = [
    {"label": "Pのみ", "kp": 12.0, "ki": 0.0, "kd": 0.0},
    {"label": "PI", "kp": 12.0, "ki": 0.8, "kd": 0.0},
    {"label": "PID", "kp": 12.0, "ki": 0.8, "kd": 8.0},
    {"label": "極端な設定", "kp": 30.0, "ki": 4.0, "kd": 0.0},
]


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(value, maximum))


@dataclass
class PIDController:
    kp: float
    ki: float
    kd: float
    output_min: float = 0.0
    output_max: float = 100.0

    integral: float = 0.0
    previous_error: float = 0.0
    initialized: bool = False

    def calculate(self, target: float, current: float, dt: float) -> float:
        error = target - current
        self.integral += error * dt

        if self.ki != 0:
            integral_min = self.output_min / self.ki
            integral_max = self.output_max / self.ki
            self.integral = clamp(self.integral, integral_min, integral_max)

        if self.initialized:
            derivative = (error - self.previous_error) / dt
        else:
            derivative = 0.0
            self.initialized = True

        output = (
            self.kp * error
            + self.ki * self.integral
            + self.kd * derivative
        )

        self.previous_error = error
        return clamp(output, self.output_min, self.output_max)


def run_simulation(kp: float, ki: float, kd: float) -> list[float]:
    """乱数ノイズを使わずに再現性のある比較を行う。"""
    controller = PIDController(kp=kp, ki=ki, kd=kd)
    room = RoomSimulator(
        initial_temperature=INITIAL_TEMPERATURE,
        outside_temperature=OUTSIDE_TEMPERATURE,
        heater_gain=HEATER_GAIN,
        noise_amplitude=0.0,
    )
    history = [room.temperature]

    for _ in range(SIMULATION_STEPS):
        heater_power = controller.calculate(TARGET_TEMPERATURE, room.temperature, DT)
        room.step_power(heater_power)
        history.append(room.temperature)

    return history


def main() -> None:
    plt.figure(figsize=(9, 5))

    for experiment in EXPERIMENTS:
        history = run_simulation(experiment["kp"], experiment["ki"], experiment["kd"])
        plt.plot(history, label=experiment["label"])

    plt.axhline(TARGET_TEMPERATURE, color="gray", linestyle="--", linewidth=1, label="目標温度")
    plt.xlabel("ステップ")
    plt.ylabel("室温（℃）")
    plt.title("制御方式ごとの室温の推移")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    output_path = "pid_comparison.png"
    plt.savefig(output_path)
    print(f"グラフを {output_path} に保存しました。")

    try:
        plt.show()
    except Exception:
        # 画面が無い環境（サーバー等）ではshow()に失敗することがあるが、
        # PNGは保存済みなので問題ない。
        pass


if __name__ == "__main__":
    main()
