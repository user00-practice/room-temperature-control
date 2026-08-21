"""
06_gui_pid_simulator.py

TkinterによるPID制御シミュレーター（最終課題のベース）。

【追加機能1】温度推移のグラフ表示
最終課題の発展仕様「温度推移のグラフ表示（04b_pid_comparison_plot.pyを参考に
する）」に対応するため、画面右側にmatplotlibのグラフをTkinterの中に埋め込んで
いる。04b・04cはシミュレーション終了後にグラフを1枚保存する方式だったが、
こちらは運転中にリアルタイムで折れ線が伸びていく方式。

表示件数が際限なく増えるとグラフの描画が徐々に重くなるため、直近
MAX_HISTORY_POINTS件だけを保持し、それより古い点は捨てている（デモ用途の
ため、CSV保存などをしたい場合は05_sensor_fault_and_log.pyの仕組みと組み合わ
せるとよい）。

【追加機能2】Kp・Ki・Kdスライダーの数値表示とリセット
スライダーの位置だけでは正確な値が読み取りにくいため、各スライダーの右側に
現在値を表示する。また、「リセット」ボタンを押したときに室温・PID内部状態
だけでなく、Kp・Ki・Kdのスライダー自体も既定値（DEFAULT_KP等）に戻すように
している（目標温度スライダーは、授業で目標値を変えたまま次の試行に移りたい
場合を考慮し、従来通りリセット対象に含めていない）。

matplotlibがインストールされていない場合は
    pip install matplotlib
を実行すること。
"""

import logging
import tkinter as tk
from collections import deque
from tkinter import ttk

import matplotlib
import matplotlib.font_manager as fm

matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

from room_simulator import RoomSimulator

# インストールされているフォントの中から、日本語が表示できるものを実際に探して
# 1つだけ選ぶ（04b_pid_comparison_plot.py・04c_disturbance_experiment.pyと同じ処理）。
_JAPANESE_FONT_CANDIDATES = [
    "IPAexGothic", "Noto Sans CJK JP", "Yu Gothic", "Meiryo", "MS Gothic", "Hiragino Sans",
]
_installed_font_names = {f.name for f in fm.fontManager.ttflist}
for _font_name in _JAPANESE_FONT_CANDIDATES:
    if _font_name in _installed_font_names:
        matplotlib.rcParams["font.family"] = _font_name
        break
else:
    print(
        "警告: 日本語フォントが見つからなかったため、グラフ内の日本語が文字化け"
        "（□）することがあります。日本語フォント（例: IPAexGothic）をインストール"
        "すると解消します。"
    )
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

# グラフに表示しておく点の最大数（これより古い点は左から消えていく）
MAX_HISTORY_POINTS = 300

# リセット時にKp・Ki・Kdを戻す既定値（__init__での初期値と同じ）
DEFAULT_KP = 12.0
DEFAULT_KI = 0.8
DEFAULT_KD = 8.0


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(value, maximum))


class PIDController:
    def __init__(self, output_min: float = 0.0, output_max: float = 100.0) -> None:
        self.output_min = output_min
        self.output_max = output_max
        self.integral = 0.0
        self.previous_error = 0.0
        self.initialized = False

    def reset(self) -> None:
        self.integral = 0.0
        self.previous_error = 0.0
        self.initialized = False

    def calculate(
        self,
        target: float,
        current: float,
        kp: float,
        ki: float,
        kd: float,
        dt: float
    ) -> float:
        error = target - current
        self.integral += error * dt

        # アンチワインドアップ：出力飽和中もintegralが増え続けるのを防ぐ。
        if ki != 0:
            integral_min = self.output_min / ki
            integral_max = self.output_max / ki
            self.integral = clamp(self.integral, integral_min, integral_max)

        if self.initialized:
            derivative = (error - self.previous_error) / dt
        else:
            derivative = 0.0
            self.initialized = True

        self.previous_error = error

        output = (
            kp * error
            + ki * self.integral
            + kd * derivative
        )

        return clamp(output, self.output_min, self.output_max)


class TemperatureSimulator:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("PID温度制御シミュレーター")

        # 室温そのもの（RoomSimulator＝仮想の部屋）と、制御ロジック（PIDController）
        # は別のオブジェクトとして持つ。GUI側はどちらにも「値を渡して結果を受け取る」
        # だけで、部屋の物理モデルの中身には関知しない。
        self.room = RoomSimulator(
            initial_temperature=18.0,
            outside_temperature=15.0,
            heat_loss_coefficient=0.01,
            heater_gain=0.002,
        )
        self.running = False
        self.controller = PIDController()
        self.step_count = 0

        # グラフ用の履歴（左から古い順）。dequeにすることで、maxlenを超えた分は
        # 自動的に左端から捨てられる。
        self.step_history: deque = deque(maxlen=MAX_HISTORY_POINTS)
        self.temperature_history: deque = deque(maxlen=MAX_HISTORY_POINTS)
        self.target_history: deque = deque(maxlen=MAX_HISTORY_POINTS)

        self.target_var = tk.DoubleVar(value=25.0)
        self.kp_var = tk.DoubleVar(value=DEFAULT_KP)
        self.ki_var = tk.DoubleVar(value=DEFAULT_KI)
        self.kd_var = tk.DoubleVar(value=DEFAULT_KD)

        self.temperature_var = tk.StringVar(value="18.00 ℃")
        self.output_var = tk.StringVar(value="0.0 %")
        self.status_var = tk.StringVar(value="停止中")

        # 目標温度はスライダーの位置だけでは数値が読み取りにくいため、
        # 現在値を文字列として表示するための変数を用意する。
        # target_varが変化するたびに自動的に追従させる（開始前でも反映される）。
        self.target_display_var = tk.StringVar()
        self.target_var.trace_add("write", self._update_target_display)
        self._update_target_display()

        self._build_ui()
        self._build_graph()

    def _update_target_display(self, *_args) -> None:
        self.target_display_var.set(f"{self.target_var.get():.1f} ℃")

    def _build_ui(self) -> None:
        frame = ttk.Frame(self.root, padding=15)
        frame.grid(row=0, column=0, sticky="n")

        ttk.Label(frame, text="現在温度").grid(row=0, column=0, sticky="w")
        ttk.Label(
            frame,
            textvariable=self.temperature_var,
            font=("", 20)
        ).grid(row=0, column=1, sticky="w")

        ttk.Label(frame, text="目標温度").grid(row=1, column=0, sticky="w")
        ttk.Label(
            frame,
            textvariable=self.target_display_var,
            font=("", 20)
        ).grid(row=1, column=1, sticky="w")

        ttk.Label(frame, text="ヒーター出力").grid(row=2, column=0, sticky="w")
        ttk.Label(frame, textvariable=self.output_var).grid(row=2, column=1, sticky="w")

        ttk.Label(frame, text="状態").grid(row=3, column=0, sticky="w")
        ttk.Label(frame, textvariable=self.status_var).grid(row=3, column=1, sticky="w")

        self._add_scale(frame, "目標温度設定", self.target_var, 15, 35, 4)
        # Kp・Ki・Kdは値の読み取りが重要なため、show_value=Trueでスライダーの
        # 右側に現在値を表示する。
        self._add_scale(frame, "Kp", self.kp_var, 0, 30, 5, show_value=True)
        self._add_scale(frame, "Ki", self.ki_var, 0, 5, 6, show_value=True, decimals=2)
        self._add_scale(frame, "Kd", self.kd_var, 0, 20, 7, show_value=True)

        ttk.Button(frame, text="開始", command=self.start).grid(row=8, column=0, pady=10)
        ttk.Button(frame, text="停止", command=self.stop).grid(row=8, column=1, pady=10)
        ttk.Button(frame, text="リセット", command=self.reset).grid(row=8, column=2, pady=10)

    def _add_scale(
        self,
        frame: ttk.Frame,
        label: str,
        variable: tk.DoubleVar,
        minimum: float,
        maximum: float,
        row: int,
        show_value: bool = False,
        decimals: int = 1,
    ) -> None:
        ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w")
        scale = ttk.Scale(
            frame,
            from_=minimum,
            to=maximum,
            variable=variable,
            orient=tk.HORIZONTAL,
            length=300
        )
        scale.grid(row=row, column=1, columnspan=2)

        if show_value:
            value_display_var = tk.StringVar()

            def _update_value_display(
                *_args,
                variable=variable,
                value_display_var=value_display_var,
                decimals=decimals,
            ) -> None:
                value_display_var.set(f"{variable.get():.{decimals}f}")

            variable.trace_add("write", _update_value_display)
            _update_value_display()

            ttk.Label(frame, textvariable=value_display_var, width=6).grid(
                row=row, column=3, sticky="w"
            )

    def _build_graph(self) -> None:
        graph_frame = ttk.Frame(self.root, padding=15)
        graph_frame.grid(row=0, column=1, sticky="n")

        self.figure = Figure(figsize=(5.5, 4), dpi=100)
        self.ax = self.figure.add_subplot(111)
        self.ax.set_xlabel("ステップ")
        self.ax.set_ylabel("室温（℃）")
        self.ax.grid(alpha=0.3)

        (self.temperature_line,) = self.ax.plot([], [], label="室温", color="tab:orange")
        (self.target_line,) = self.ax.plot(
            [], [], label="目標温度", color="gray", linestyle="--"
        )
        self.ax.legend(loc="lower right")
        self.figure.tight_layout()

        self.canvas = FigureCanvasTkAgg(self.figure, master=graph_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().grid(row=0, column=0)

    def _redraw_graph(self) -> None:
        self.temperature_line.set_data(self.step_history, self.temperature_history)
        self.target_line.set_data(self.step_history, self.target_history)

        self.ax.relim()
        self.ax.autoscale_view()
        self.canvas.draw_idle()

    def start(self) -> None:
        if not self.running:
            self.running = True
            self.status_var.set("運転中")
            self.update_simulation()

    def stop(self) -> None:
        self.running = False
        self.status_var.set("停止中")

    def reset(self) -> None:
        self.running = False
        self.room.temperature = 18.0
        self.controller.reset()
        self.step_count = 0
        self.step_history.clear()
        self.temperature_history.clear()
        self.target_history.clear()

        # Kp・Ki・Kdのスライダーも既定値に戻す。DoubleVar.set()を呼ぶと
        # trace_addで登録済みの表示更新（_update_value_display）も自動的に
        # 呼び出されるため、スライダー横の数値表示も一緒に既定値へ戻る。
        self.kp_var.set(DEFAULT_KP)
        self.ki_var.set(DEFAULT_KI)
        self.kd_var.set(DEFAULT_KD)

        self.temperature_var.set("18.00 ℃")
        self.output_var.set("0.0 %")
        self.status_var.set("リセット")
        self._redraw_graph()

    def update_simulation(self) -> None:
        if not self.running:
            return

        dt = 0.2
        target = self.target_var.get()
        output = self.controller.calculate(
            target=target,
            current=self.room.temperature,
            kp=self.kp_var.get(),
            ki=self.ki_var.get(),
            kd=self.kd_var.get(),
            dt=dt
        )

        self.room.step_power(output)
        self.step_count += 1

        self.temperature_var.set(f"{self.room.temperature:.2f} ℃")
        self.output_var.set(f"{output:.1f} %")

        self.step_history.append(self.step_count)
        self.temperature_history.append(self.room.temperature)
        self.target_history.append(target)
        self._redraw_graph()

        self.root.after(200, self.update_simulation)


def main() -> None:
    root = tk.Tk()
    TemperatureSimulator(root)
    root.mainloop()


if __name__ == "__main__":
    main()
