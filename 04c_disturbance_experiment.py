"""
【任意演習】外乱実験。

シミュレーション途中で外気温が一時的に下がる場面（倉庫のドアが開いた状況を
想定）を再現し、PID制御がどのように室温を目標値まで戻すかを観察する。
フィードバック制御が外乱に対してどの程度頑健かを体験することが目的。

実行方法：
    python 04c_disturbance_experiment.py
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
# 開始温度をあえて目標温度からずらしている。目標温度ちょうどから始めると、
# 最初のステップでは偏差が0のためヒーター出力も0%になり、それでも外気温との
# 熱損失で室温が下がり始める（＝外乱とは無関係な、開始直後だけの下降）。
# これが外乱区間（ステップ50〜65）の下降と紛らわしくグラフを読みにくくする
# ため、他のファイルと同じ18℃から始めて先に目標値へ収束させておき、
# 収束済みの状態に対して外乱を与える構成にしている。
INITIAL_TEMPERATURE = 18.0
NORMAL_OUTSIDE_TEMPERATURE = 15.0

# ドアが開いて外気（冷たい風）が入ってくる想定の外乱区間
DISTURBANCE_OUTSIDE_TEMPERATURE = -5.0
DISTURBANCE_START_STEP = 50
DISTURBANCE_END_STEP = 65

SIMULATION_STEPS = 150
DT = 1.0

# 04_pid_control.py・04b_pid_comparison_plot.pyと物理条件を揃えるため、
# room_simulator.pyの既定値（heater_gain=0.01）より強めのヒーター効きを
# 使用する。room_simulator.py自体は変更していない。
HEATER_GAIN = 0.05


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


def main() -> None:
    controller = PIDController(kp=12.0, ki=0.8, kd=8.0)
    room = RoomSimulator(
        initial_temperature=INITIAL_TEMPERATURE,
        outside_temperature=NORMAL_OUTSIDE_TEMPERATURE,
        heater_gain=HEATER_GAIN,
        noise_amplitude=0.0,
    )

    temperature_history = [room.temperature]
    disturbance_flags = [False]

    for step in range(SIMULATION_STEPS):
        is_disturbed = DISTURBANCE_START_STEP <= step < DISTURBANCE_END_STEP
        # 外乱区間だけ外気温が下がる（ドアが開いているイメージ）。RoomSimulator
        # の外気温はいつでも書き換えられるので、区間の開始・終了で切り替えるだけでよい。
        room.outside_temperature = (
            DISTURBANCE_OUTSIDE_TEMPERATURE if is_disturbed else NORMAL_OUTSIDE_TEMPERATURE
        )

        heater_power = controller.calculate(TARGET_TEMPERATURE, room.temperature, DT)
        room.step_power(heater_power)

        temperature_history.append(room.temperature)
        disturbance_flags.append(is_disturbed)

        if step == DISTURBANCE_START_STEP:
            print(f"{step:03d}ステップ ドアが開いた（外気温 {DISTURBANCE_OUTSIDE_TEMPERATURE}℃ が流入）")
        if step == DISTURBANCE_END_STEP - 1:
            print(f"{step:03d}ステップ ドアが閉まった（外気温 {NORMAL_OUTSIDE_TEMPERATURE}℃ に復帰）")

        print(f"{step:03d}ステップ 室温={room.temperature:6.2f}℃ 出力={heater_power:6.1f}%")

    plt.figure(figsize=(9, 5))
    plt.plot(temperature_history, label="室温")
    plt.axhline(TARGET_TEMPERATURE, color="gray", linestyle="--", linewidth=1, label="目標温度")
    plt.axvspan(
        DISTURBANCE_START_STEP,
        DISTURBANCE_END_STEP,
        color="red",
        alpha=0.15,
        label="外乱区間（ドア開放）",
    )
    plt.xlabel("ステップ")
    plt.ylabel("室温（℃）")
    plt.title("外乱（外気温の一時的な低下）に対するPID制御の応答")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    output_path = "disturbance_experiment.png"
    plt.savefig(output_path)
    print(f"グラフを {output_path} に保存しました。")

    try:
        plt.show()
    except Exception:
        pass


if __name__ == "__main__":
    main()
