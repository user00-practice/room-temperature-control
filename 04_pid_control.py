import time
from dataclasses import dataclass

from room_simulator import RoomSimulator

# シミュレーション上の1ステップが表す時間の長さ（この値がPID計算のdtに使われる）。
SIMULATION_DT = 1.0
# 画面表示のペースを調整するための待ち時間。SIMULATION_DTとは独立していて、
# 実際の経過時間とは対応していない（表示を見やすくするためだけの値）。
STEP_DELAY_SEC = 0.1

# room_simulator.pyの既定値（heater_gain=0.01）のままだと、表13のPID既定値
# （Kp=12, Ki=0.8, Kd=8）ではオーバーシュートが0.05℃未満しか出ず、画面上は
# 目標値にぴったり到達したようにしか見えない。ヒーターの効きを少し強めに
# することで、P・PI・PIDの違いやオーバーシュートが観察しやすくなる。
# room_simulator.py自体は変更していない。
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
    # Falseにするとアンチワインドアップを無効化できる。表13の「極端な設定」
    # （Kp=30, Ki=4, Kd=0）と組み合わせて、Trueのときとの違いを比較する。
    enable_antiwindup: bool = True

    integral: float = 0.0
    previous_error: float = 0.0
    initialized: bool = False

    def calculate(self, target: float, current: float, dt: float) -> float:
        error = target - current

        self.integral += error * dt

        # アンチワインドアップ：出力がクランプされている間もintegralが際限なく
        # 増え続けると、目標値を超えたあとも出力がすぐに下がらずオーバーシュート
        # が大きくなる（積分ワインドアップ）。そこで積分値自体も、出力の上限・
        # 下限に相当する範囲でクランプしておく。
        if self.enable_antiwindup and self.ki != 0:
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
    target = 25.0
    room = RoomSimulator(
        initial_temperature=18.0,
        heater_gain=HEATER_GAIN,
        noise_amplitude=0.03,
    )

    controller = PIDController(
        kp=12.0,
        ki=0.8,
        kd=8.0,
    )

    for step in range(120):
        heater_power = controller.calculate(target, room.temperature, SIMULATION_DT)
        error = target - room.temperature

        print(
            f"{step:03d}ステップ "
            f"室温={room.temperature:5.2f}℃ "
            f"偏差={error:6.2f} "
            f"出力={heater_power:6.1f}%"
        )

        room.step_power(heater_power)
        time.sleep(STEP_DELAY_SEC)


if __name__ == "__main__":
    main()

# 【アンチワインドアップの比較実験の目安】
# 既定値（Kp=12, Ki=0.8, Kd=8）のままではヒーター出力が飽和（100%）する時間が
# 短く、enable_antiwindupをTrue/False切り替えても差がほとんど出ない。
# 差をはっきり見せたい場合は、次のどちらか（または両方）を行う。
#   1. controller = PIDController(kp=30.0, ki=4.0, kd=0.0, enable_antiwindup=False)
#      のように「極端な設定」でenable_antiwindupを切り替えて比較する
#   2. RoomSimulator(initial_temperature=5.0, ...) のように開始温度を目標から
#      さらに離し、ヒーターが飽和し続ける時間を長くする
# この2つを組み合わせると、Trueで最大約29℃、Falseで最大約30℃前後まで
# オーバーシュートするようになり、積分ワインドアップの影響が明確に観察できる。
