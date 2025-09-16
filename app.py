import sys
import json
import os
import traceback
from typing import Optional, Dict, Any
from datetime import timedelta
from enum import Enum
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QGroupBox,
    QGridLayout,
    QProgressBar,
    QPushButton,
    QMessageBox,
    QMenuBar,
    QMenu,
    QCheckBox,
    QDialog,
    QComboBox,
    QDialogButtonBox,
    QTabWidget,
    QFrame,
    QGraphicsDropShadowEffect,
)
from PySide6.QtCore import Qt, QTimer, Signal, QThread
from PySide6.QtGui import QFont, QPalette, QColor, QAction

try:
    import truck_telemetry as tt
except ImportError:
    print("truck_telemetryライブラリがインストールされていません。")
    print("以下のコマンドでインストールしてください:")
    print("pip install truck-telemetry")
    sys.exit(1)


class GameType(Enum):
    """ゲームタイプの列挙型"""

    UNKNOWN = 0
    ETS2 = 1
    ATS = 2


class UnitSettings:
    """単位設定クラス"""

    def __init__(self):
        self.speed_unit = "km/h"
        self.distance_unit = "km"
        self.fuel_unit = "L"
        self.weight_unit = "kg"
        self.currency_symbol = "€"

    def to_dict(self):
        return {
            "speed_unit": self.speed_unit,
            "distance_unit": self.distance_unit,
            "fuel_unit": self.fuel_unit,
            "weight_unit": self.weight_unit,
            "currency_symbol": self.currency_symbol,
        }

    def from_dict(self, data):
        self.speed_unit = data.get("speed_unit", "km/h")
        self.distance_unit = data.get("distance_unit", "km")
        self.fuel_unit = data.get("fuel_unit", "L")
        self.weight_unit = data.get("weight_unit", "kg")
        self.currency_symbol = data.get("currency_symbol", "€")


class Settings:
    """アプリケーション設定クラス"""

    CONFIG_FILE = "telemetry_settings.json"

    def __init__(self):
        self.ets2_units = UnitSettings()
        self.ats_units = UnitSettings()

        # デフォルト設定
        self.ets2_units.speed_unit = "km/h"
        self.ets2_units.distance_unit = "km"
        self.ets2_units.fuel_unit = "L"
        self.ets2_units.weight_unit = "kg"
        self.ets2_units.currency_symbol = "€"

        self.ats_units.speed_unit = "mph"
        self.ats_units.distance_unit = "mi"
        self.ats_units.fuel_unit = "gal"
        self.ats_units.weight_unit = "lbs"
        self.ats_units.currency_symbol = "$"

        self.load()

    def load(self):
        """設定を読み込む"""
        if os.path.exists(self.CONFIG_FILE):
            try:
                with open(self.CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if "ets2" in data:
                        self.ets2_units.from_dict(data["ets2"])
                    if "ats" in data:
                        self.ats_units.from_dict(data["ats"])
            except Exception as e:
                print(f"設定ファイルの読み込みエラー: {e}")

    def save(self):
        """設定を保存する"""
        try:
            data = {"ets2": self.ets2_units.to_dict(), "ats": self.ats_units.to_dict()}
            with open(self.CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"設定ファイルの保存エラー: {e}")


class SettingsDialog(QDialog):
    """設定ダイアログ"""

    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.init_ui()

    def init_ui(self):
        """UIを初期化"""
        self.setWindowTitle("単位設定")
        self.setMinimumWidth(500)

        layout = QVBoxLayout()

        # タブウィジェット
        tabs = QTabWidget()

        # ETS2タブ
        ets2_tab = QWidget()
        ets2_layout = QGridLayout()

        ets2_layout.addWidget(QLabel("Euro Truck Simulator 2 設定"), 0, 0, 1, 2)

        # ETS2速度単位
        ets2_layout.addWidget(QLabel("速度単位:"), 1, 0)
        self.ets2_speed = QComboBox()
        self.ets2_speed.addItems(["km/h", "mph"])
        self.ets2_speed.setCurrentText(self.settings.ets2_units.speed_unit)
        ets2_layout.addWidget(self.ets2_speed, 1, 1)

        # ETS2距離単位
        ets2_layout.addWidget(QLabel("距離単位:"), 2, 0)
        self.ets2_distance = QComboBox()
        self.ets2_distance.addItems(["km", "mi"])
        self.ets2_distance.setCurrentText(self.settings.ets2_units.distance_unit)
        ets2_layout.addWidget(self.ets2_distance, 2, 1)

        # ETS2燃料単位
        ets2_layout.addWidget(QLabel("燃料単位:"), 3, 0)
        self.ets2_fuel = QComboBox()
        self.ets2_fuel.addItems(["L", "gal"])
        self.ets2_fuel.setCurrentText(self.settings.ets2_units.fuel_unit)
        ets2_layout.addWidget(self.ets2_fuel, 3, 1)

        # ETS2重量単位
        ets2_layout.addWidget(QLabel("重量単位:"), 4, 0)
        self.ets2_weight = QComboBox()
        self.ets2_weight.addItems(["kg", "lbs", "t"])
        self.ets2_weight.setCurrentText(self.settings.ets2_units.weight_unit)
        ets2_layout.addWidget(self.ets2_weight, 4, 1)

        # ETS2通貨
        ets2_layout.addWidget(QLabel("通貨記号:"), 5, 0)
        self.ets2_currency = QComboBox()
        self.ets2_currency.addItems(["€", "$", "£", "¥"])
        self.ets2_currency.setCurrentText(self.settings.ets2_units.currency_symbol)
        ets2_layout.addWidget(self.ets2_currency, 5, 1)

        # プリセットボタン（ETS2）
        ets2_preset_layout = QHBoxLayout()
        ets2_metric_btn = QPushButton("メートル法に設定")
        ets2_metric_btn.clicked.connect(lambda: self.set_ets2_preset("metric"))
        ets2_imperial_btn = QPushButton("インペリアル法に設定")
        ets2_imperial_btn.clicked.connect(lambda: self.set_ets2_preset("imperial"))
        ets2_preset_layout.addWidget(ets2_metric_btn)
        ets2_preset_layout.addWidget(ets2_imperial_btn)
        ets2_layout.addLayout(ets2_preset_layout, 6, 0, 1, 2)

        ets2_layout.setRowStretch(7, 1)
        ets2_tab.setLayout(ets2_layout)
        tabs.addTab(ets2_tab, "ETS2")

        # ATSタブ
        ats_tab = QWidget()
        ats_layout = QGridLayout()

        ats_layout.addWidget(QLabel("American Truck Simulator 設定"), 0, 0, 1, 2)

        # ATS速度単位
        ats_layout.addWidget(QLabel("速度単位:"), 1, 0)
        self.ats_speed = QComboBox()
        self.ats_speed.addItems(["mph", "km/h"])
        self.ats_speed.setCurrentText(self.settings.ats_units.speed_unit)
        ats_layout.addWidget(self.ats_speed, 1, 1)

        # ATS距離単位
        ats_layout.addWidget(QLabel("距離単位:"), 2, 0)
        self.ats_distance = QComboBox()
        self.ats_distance.addItems(["mi", "km"])
        self.ats_distance.setCurrentText(self.settings.ats_units.distance_unit)
        ats_layout.addWidget(self.ats_distance, 2, 1)

        # ATS燃料単位
        ats_layout.addWidget(QLabel("燃料単位:"), 3, 0)
        self.ats_fuel = QComboBox()
        self.ats_fuel.addItems(["gal", "L"])
        self.ats_fuel.setCurrentText(self.settings.ats_units.fuel_unit)
        ats_layout.addWidget(self.ats_fuel, 3, 1)

        # ATS重量単位
        ats_layout.addWidget(QLabel("重量単位:"), 4, 0)
        self.ats_weight = QComboBox()
        self.ats_weight.addItems(["lbs", "kg", "t"])
        self.ats_weight.setCurrentText(self.settings.ats_units.weight_unit)
        ats_layout.addWidget(self.ats_weight, 4, 1)

        # ATS通貨
        ats_layout.addWidget(QLabel("通貨記号:"), 5, 0)
        self.ats_currency = QComboBox()
        self.ats_currency.addItems(["$", "€", "£", "¥"])
        self.ats_currency.setCurrentText(self.settings.ats_units.currency_symbol)
        ats_layout.addWidget(self.ats_currency, 5, 1)

        # プリセットボタン（ATS）
        ats_preset_layout = QHBoxLayout()
        ats_imperial_btn = QPushButton("インペリアル法に設定")
        ats_imperial_btn.clicked.connect(lambda: self.set_ats_preset("imperial"))
        ats_metric_btn = QPushButton("メートル法に設定")
        ats_metric_btn.clicked.connect(lambda: self.set_ats_preset("metric"))
        ats_preset_layout.addWidget(ats_imperial_btn)
        ats_preset_layout.addWidget(ats_metric_btn)
        ats_layout.addLayout(ats_preset_layout, 6, 0, 1, 2)

        ats_layout.setRowStretch(7, 1)
        ats_tab.setLayout(ats_layout)
        tabs.addTab(ats_tab, "ATS")

        layout.addWidget(tabs)

        # ボタン
        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel, Qt.Horizontal
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.setLayout(layout)

    def set_ets2_preset(self, preset):
        """ETS2のプリセットを設定"""
        if preset == "metric":
            self.ets2_speed.setCurrentText("km/h")
            self.ets2_distance.setCurrentText("km")
            self.ets2_fuel.setCurrentText("L")
            self.ets2_weight.setCurrentText("kg")
            self.ets2_currency.setCurrentText("€")
        elif preset == "imperial":
            self.ets2_speed.setCurrentText("mph")
            self.ets2_distance.setCurrentText("mi")
            self.ets2_fuel.setCurrentText("gal")
            self.ets2_weight.setCurrentText("lbs")
            self.ets2_currency.setCurrentText("£")

    def set_ats_preset(self, preset):
        """ATSのプリセットを設定"""
        if preset == "imperial":
            self.ats_speed.setCurrentText("mph")
            self.ats_distance.setCurrentText("mi")
            self.ats_fuel.setCurrentText("gal")
            self.ats_weight.setCurrentText("lbs")
            self.ats_currency.setCurrentText("$")
        elif preset == "metric":
            self.ats_speed.setCurrentText("km/h")
            self.ats_distance.setCurrentText("km")
            self.ats_fuel.setCurrentText("L")
            self.ats_weight.setCurrentText("kg")
            self.ats_currency.setCurrentText("$")

    def accept(self):
        """設定を保存してダイアログを閉じる"""
        # ETS2設定を保存
        self.settings.ets2_units.speed_unit = self.ets2_speed.currentText()
        self.settings.ets2_units.distance_unit = self.ets2_distance.currentText()
        self.settings.ets2_units.fuel_unit = self.ets2_fuel.currentText()
        self.settings.ets2_units.weight_unit = self.ets2_weight.currentText()
        self.settings.ets2_units.currency_symbol = self.ets2_currency.currentText()

        # ATS設定を保存
        self.settings.ats_units.speed_unit = self.ats_speed.currentText()
        self.settings.ats_units.distance_unit = self.ats_distance.currentText()
        self.settings.ats_units.fuel_unit = self.ats_fuel.currentText()
        self.settings.ats_units.weight_unit = self.ats_weight.currentText()
        self.settings.ats_units.currency_symbol = self.ats_currency.currentText()

        # ファイルに保存
        self.settings.save()

        super().accept()


class GameConfig:
    """ゲーム固有の設定"""

    def __init__(self, game_type: GameType, unit_settings: UnitSettings):
        self.game_type = game_type
        self.unit_settings = unit_settings

        if game_type == GameType.ETS2:
            self.name = "Euro Truck Simulator 2"
            self.short_name = "ETS2"
            self.theme_color = "#4CAF50"  # Green
            self.accent_color = "#76d275"
        elif game_type == GameType.ATS:
            self.name = "American Truck Simulator"
            self.short_name = "ATS"
            self.theme_color = "#2196F3"  # Blue
            self.accent_color = "#64b5f6"
        else:
            self.name = "Unknown Game"
            self.short_name = "???"
            self.theme_color = "#9E9E9E"  # Gray
            self.accent_color = "#BDBDBD"


class UnitConverter:
    """単位変換ユーティリティ"""

    @staticmethod
    def convert_speed(value, from_unit, to_unit):
        """速度を変換"""
        if from_unit == to_unit:
            return value
        if from_unit == "m/s":
            if to_unit == "km/h":
                return value * 3.6
            elif to_unit == "mph":
                return value * 2.23694
        return value

    @staticmethod
    def convert_distance(value, from_unit, to_unit):
        """距離を変換"""
        if from_unit == to_unit:
            return value
        if from_unit == "m":
            if to_unit == "km":
                return value / 1000
            elif to_unit == "mi":
                return value * 0.000621371
        elif from_unit == "km":
            if to_unit == "mi":
                return value * 0.621371
            elif to_unit == "m":
                return value * 1000
        elif from_unit == "mi":
            if to_unit == "km":
                return value / 0.621371
            elif to_unit == "m":
                return value / 0.000621371
        return value

    @staticmethod
    def convert_fuel(value, from_unit, to_unit):
        """燃料を変換"""
        if from_unit == to_unit:
            return value
        if from_unit == "L":
            if to_unit == "gal":
                return value * 0.264172
        elif from_unit == "gal":
            if to_unit == "L":
                return value / 0.264172
        return value

    @staticmethod
    def convert_weight(value, from_unit, to_unit):
        """重量を変換"""
        if from_unit == to_unit:
            return value
        if from_unit == "kg":
            if to_unit == "lbs":
                return value * 2.20462
            elif to_unit == "t":
                return value / 1000
        elif from_unit == "lbs":
            if to_unit == "kg":
                return value / 2.20462
            elif to_unit == "t":
                return value / 2204.62
        elif from_unit == "t":
            if to_unit == "kg":
                return value * 1000
            elif to_unit == "lbs":
                return value * 2204.62
        return value


class TelemetryReader(QThread):
    """テレメトリーデータを読み込むワーカースレッド"""

    data_updated = Signal(dict)
    error_occurred = Signal(str)
    connection_status = Signal(bool)
    game_detected = Signal(GameType)

    def __init__(self):
        super().__init__()
        self.running = False
        self.initialized = False
        self.last_game_type = GameType.UNKNOWN

    def run(self):
        """truck_telemetryからデータを継続的に読み込む"""
        self.running = True

        try:
            # truck_telemetryを初期化
            if not self.initialized:
                tt.init()
                self.initialized = True
                self.connection_status.emit(True)

            while self.running:
                try:
                    # テレメトリーデータを取得
                    data = tt.get_data()

                    if data:
                        # ゲームタイプを検出
                        game_id = data.get("game", 0)
                        current_game = GameType.UNKNOWN

                        if game_id == 1:
                            current_game = GameType.ETS2
                        elif game_id == 2:
                            current_game = GameType.ATS

                        # ゲームが変わった場合は通知
                        if current_game != self.last_game_type:
                            self.game_detected.emit(current_game)
                            self.last_game_type = current_game

                        # ゲームが実行中かチェック（sdkActiveフィールドで判断）
                        if data.get("sdkActive", False):
                            self.data_updated.emit(data)
                        else:
                            self.error_occurred.emit(
                                "ゲームが一時停止中またはメニュー画面です"
                            )
                    else:
                        self.error_occurred.emit(
                            "データを取得できません。ゲームが起動していることを確認してください。"
                        )

                except Exception as e:
                    self.error_occurred.emit(f"データ取得エラー: {e}")

                # 100ms間隔で更新
                self.msleep(100)

        except Exception as e:
            self.connection_status.emit(False)
            self.error_occurred.emit(
                f"接続エラー: {e}\nゲームが起動していることを確認してください。"
            )

    def stop(self):
        """スレッドを停止"""
        self.running = False


# 置き換えに必要な追加インポート：
# from PySide6.QtWidgets import QFrame, QGraphicsDropShadowEffect
# 上の2つを既存の import ブロックに足してください。


class OverlayWindow(QWidget):
    """薄いピル型・ガラス風のトップオーバーレイ（ETS2/ATS風）"""

    def __init__(self):
        super().__init__()
        self.was_visible = True
        self.auto_hide = True
        self.game_config = None
        self.unit_converter = UnitConverter()
        self._accent = "#76d275"  # デフォルト
        self._theme = "#4CAF50"
        self.init_ui()

    def set_game_config(self, game_config: GameConfig):
        """ゲーム設定を更新"""
        self.game_config = game_config
        self._theme = game_config.theme_color
        self._accent = game_config.accent_color
        self.update_theme()

    def init_ui(self):
        self.setWindowTitle("Truck Sim Overlay")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(
            Qt.WA_NoSystemBackground, True
        )  # ← 追加：透過での再描画を安定化

        screen = QApplication.primaryScreen().geometry()
        window_width = min(1600, int(screen.width() * 0.9))
        # 高さを少し増やして余白を確保（もしくは外枠マージンで吸収）
        window_height = 78
        x_pos = (screen.width() - window_width) // 2
        y_pos = 12
        self.setGeometry(x_pos, y_pos, window_width, window_height)

        # ルート（透過のトップレベル）
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ★ パディング用のコンテナ（シャドウのはみ出しを内側で吸収）
        padding = QWidget(self)
        padding_layout = QVBoxLayout(padding)
        # blur=20 なら上下左右 14〜16px 程度あれば安全
        padding_layout.setContentsMargins(16, 16, 16, 16)  # ← 重要
        padding_layout.setSpacing(0)
        root.addWidget(padding)

        # ガラス風の本体（ここにだけシャドウを付ける）
        self.background = QWidget(padding)
        self.background.setObjectName("glass")
        self.background.setStyleSheet(self._glass_stylesheet("#4CAF50", "#76d275"))
        padding_layout.addWidget(self.background)

        # シャドウは blur を少し下げ、offset を 0 に
        glow = QGraphicsDropShadowEffect(self.background)
        glow.setBlurRadius(20)  # 28 → 20
        glow.setOffset(0, 0)  # 0,6 → 0,0（負の領域を作らない）
        glow.setColor(QColor(0, 0, 0, 140))
        self.background.setGraphicsEffect(glow)

        h = QHBoxLayout(self.background)
        h.setContentsMargins(18, 10, 18, 10)
        h.setSpacing(16)

        # タイポ（小見出し）
        title_css = """
            QLabel {
                color: rgba(255,255,255,0.55);
                font-size: 10px;
                font-weight: 600;
                letter-spacing: .6px;
            }
        """
        value_css = """
            QLabel {
                color: #ffffff;
                font-size: 18px;
                font-weight: 800;
            }
        """
        subvalue_css = """
            QLabel {
                color: rgba(255,255,255,0.85);
                font-size: 12px;
                font-weight: 600;
            }
        """
        bar_css_tpl = """
            QProgressBar {{
                background-color: rgba(255,255,255,0.08);
                border: 0px;
                border-radius: 3px;
                text-align: center;
                height: 6px;
                min-width: 120px;
            }}
            QProgressBar::chunk {{
                background-color: {chunk};
                border-radius: 3px;
            }}
        """

        # 小さな“ピル”を作るヘルパ
        def pill():
            w = QWidget()
            l = QVBoxLayout(w)
            l.setContentsMargins(10, 0, 10, 0)
            l.setSpacing(0)
            return w, l

        def add_divider():
            line = QFrame()
            line.setFrameShape(QFrame.VLine)
            line.setStyleSheet(
                "QFrame { background: rgba(255,255,255,0.1); max-width:1px; }"
            )
            line.setFixedWidth(1)
            h.addWidget(line)

        # ───── Game
        game_w, game_l = pill()
        game_title = QLabel("GAME")
        game_title.setStyleSheet(title_css)
        self.game_label = QLabel("---")
        self.game_label.setStyleSheet(value_css)
        self.game_label.setAlignment(Qt.AlignCenter)
        game_l.addWidget(game_title)
        game_l.addWidget(self.game_label)
        h.addWidget(game_w)

        add_divider()

        # ───── Speed
        speed_w, speed_l = pill()
        speed_title = QLabel("SPEED")
        speed_title.setStyleSheet(title_css)
        self.speed_label = QLabel("--")
        self.speed_label.setStyleSheet(value_css)
        self.speed_label.setAlignment(Qt.AlignLeft)
        speed_l.addWidget(speed_title)
        speed_l.addWidget(self.speed_label)
        h.addWidget(speed_w)

        add_divider()

        # ───── Fuel（％＋極細バー）
        fuel_w, fuel_l = pill()
        fuel_title = QLabel("FUEL")
        fuel_title.setStyleSheet(title_css)
        self.fuel_label = QLabel("--%")
        self.fuel_label.setStyleSheet(value_css)
        self.fuel_bar = QProgressBar()
        self.fuel_bar.setTextVisible(False)
        self.fuel_bar.setFixedHeight(6)
        self.fuel_bar.setStyleSheet(bar_css_tpl.format(chunk="rgba(85,255,85,0.9)"))
        fuel_l.addWidget(fuel_title)
        fuel_l.addWidget(self.fuel_label)
        fuel_l.addSpacing(6)
        fuel_l.addWidget(self.fuel_bar)
        h.addWidget(fuel_w)

        add_divider()

        # ───── Rest（hh:mm）
        rest_w, rest_l = pill()
        rest_title = QLabel("REST")
        rest_title.setStyleSheet(title_css)
        self.fatigue_label = QLabel("--:--")
        self.fatigue_label.setStyleSheet(value_css)
        rest_l.addWidget(rest_title)
        rest_l.addWidget(self.fatigue_label)
        h.addWidget(rest_w)

        add_divider()

        # ───── Job（A → B）
        job_w, job_l = pill()
        job_title = QLabel("JOB")
        job_title.setStyleSheet(title_css)

        # 1行目（都市 + 会社）
        self.delivery_label = QLabel("No delivery")
        self.delivery_label.setStyleSheet(subvalue_css)
        self.delivery_label.setAlignment(Qt.AlignLeft)

        # 2行目（貨物）
        self.cargo_label = QLabel("")
        self.cargo_label.setStyleSheet(
            "QLabel { color: rgba(255,255,255,0.7); font-size: 11px; }"
        )
        self.cargo_label.setAlignment(Qt.AlignLeft)

        job_l.addWidget(job_title)
        job_l.addWidget(self.delivery_label)
        job_l.addWidget(self.cargo_label)
        h.addWidget(job_w, 1)
        add_divider()

        # ───── Distance
        dist_w, dist_l = pill()
        dist_title = QLabel("REMAIN")
        dist_title.setStyleSheet(title_css)
        self.distance_label = QLabel("--")
        self.distance_label.setStyleSheet(value_css)
        dist_l.addWidget(dist_title)
        dist_l.addWidget(self.distance_label)
        h.addWidget(dist_w)

        add_divider()

        # ───── Progress（％＋極細バー）
        prog_w, prog_l = pill()
        prog_title = QLabel("PROGRESS")
        prog_title.setStyleSheet(title_css)
        self.progress_label = QLabel("--%")
        self.progress_label.setStyleSheet(value_css)
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setStyleSheet(
            bar_css_tpl.format(chunk="rgba(85,170,255,0.9)")
        )
        prog_l.addWidget(prog_title)
        prog_l.addWidget(self.progress_label)
        prog_l.addSpacing(6)
        prog_l.addWidget(self.progress_bar)
        h.addWidget(prog_w)

        self.update_theme()

    def _glass_stylesheet(self, theme, accent):
        # 半透明＋僅かなグラデ＋発光枠（ETS2/ATSカラーに追従）
        return f"""
            QWidget#glass {{
                background-color: rgba(20,20,20,165);
                background-image: linear-gradient(180deg, rgba(255,255,255,0.06), rgba(0,0,0,0.00));
                border-radius: 16px;
                border: 1px solid rgba(255,255,255,0.08);
                box-shadow: 0 12px 28px rgba(0,0,0,0.35);
            }}
        """

    def update_theme(self):
        """ゲームに応じて微調整（枠色やバー色を更新）"""
        accent = self._accent
        theme = self._theme
        # 外枠アクセント（内側の細線にうっすら反映）
        self.background.setStyleSheet(self._glass_stylesheet(theme, accent))

    def update_data(self, data: Dict[str, Any]):
        """データを更新（色・値のロジックは既存と互換）"""
        try:
            if not self.game_config:
                return

            sdk_active = data.get("sdkActive", False)
            paused = data.get("paused", False)
            engine_enabled = data.get("engineEnabled", False)
            is_driving_screen = sdk_active and (not paused or engine_enabled)

            if self.auto_hide:
                if is_driving_screen and not paused:
                    if not self.isVisible():
                        self.show()
                        self.was_visible = True
                else:
                    if self.isVisible():
                        self.hide()
                        self.was_visible = False

            if not is_driving_screen:
                return

            units = self.game_config.unit_settings

            # ── Game
            self.game_label.setText(self.game_config.short_name)

            # ── Speed
            speed_mps = data.get("speed", 0)
            speed = self.unit_converter.convert_speed(
                speed_mps, "m/s", units.speed_unit
            )
            self.speed_label.setText(f"{speed:.0f} {units.speed_unit}")

            # 速度の色分け（看板カラー風）
            speed_limit = 90 if units.speed_unit == "km/h" else 55
            if speed > speed_limit:
                speed_css = "rgba(255,85,85,1.0)"  # 赤
            elif speed > speed_limit * 0.9:
                speed_css = "rgba(255,170,0,1.0)"  # 黄
            else:
                speed_css = "rgba(255,255,255,1.0)"  # 白
            self.speed_label.setStyleSheet(
                f"QLabel {{ color: {speed_css}; font-size:18px; font-weight:800; }}"
            )

            # ── Fuel
            fuel = data.get("fuel", 0)
            fuel_capacity = data.get("fuelCapacity", 1)
            fuel_percent = (fuel / fuel_capacity * 100) if fuel_capacity > 0 else 0
            self.fuel_label.setText(f"{fuel_percent:.0f}%")
            self.fuel_bar.setValue(int(max(0, min(100, fuel_percent))))

            if fuel_percent < 15:
                fcol = "rgba(255,85,85,0.95)"
            elif fuel_percent < 30:
                fcol = "rgba(255,170,0,0.95)"
            else:
                fcol = "rgba(85,255,85,0.95)"
            self.fuel_label.setStyleSheet(
                f"QLabel {{ color: {fcol}; font-size:18px; font-weight:800; }}"
            )
            self.fuel_bar.setStyleSheet(
                f"""
                QProgressBar {{
                    background-color: rgba(255,255,255,0.08);
                    border: 0px; border-radius: 3px; height: 6px;
                }}
                QProgressBar::chunk {{
                    background-color: {fcol};
                    border-radius: 3px;
                }}
                """
            )

            # ── Rest (fatigue)
            rest_stop = data.get("restStop", 0)
            hours = rest_stop // 60
            minutes = rest_stop % 60
            self.fatigue_label.setText(f"{hours:02d}:{minutes:02d}")

            if rest_stop < 60:
                rcol = "rgba(255,85,85,1.0)"
            elif rest_stop < 120:
                rcol = "rgba(255,170,0,1.0)"
            else:
                rcol = "rgba(85,255,85,1.0)"
            self.fatigue_label.setStyleSheet(
                f"QLabel {{ color: {rcol}; font-size:18px; font-weight:800; }}"
            )

            # ── Job & Distance & Progress
            on_job = data.get("onJob", False)
            if on_job:
                src_city = data.get("citySrc", "--")
                dst_city = data.get("cityDst", "--")
                src_comp = data.get("compSrc", "")
                dst_comp = data.get("compDst", "")
                cargo = data.get("cargo", "")

                # 都市 + 会社
                src_txt = f"{src_city} ({src_comp})" if src_comp else src_city
                dst_txt = f"{dst_city} ({dst_comp})" if dst_comp else dst_city
                self.delivery_label.setText(f"{src_txt} → {dst_txt}")

                # 貨物
                self.cargo_label.setText(f"Cargo: {cargo}" if cargo else "")

                # remain distance
                route_m = data.get("routeDistance", 0)
                distance = self.unit_converter.convert_distance(
                    route_m, "m", units.distance_unit
                )
                self.distance_label.setText(f"{distance:.0f} {units.distance_unit}")

                # progress from planned
                planned_km = data.get("plannedDistanceKm", 0)
                planned = self.unit_converter.convert_distance(
                    planned_km, "km", units.distance_unit
                )
                if planned > 0:
                    traveled = max(0, planned - distance)
                    progress_percent = min(100, (traveled / planned * 100))
                    self.progress_label.setText(f"{progress_percent:.0f}%")
                    self.progress_bar.setValue(int(progress_percent))

                    if progress_percent > 75:
                        pcol = "rgba(85,255,85,0.95)"
                    elif progress_percent > 50:
                        pcol = "rgba(85,170,255,0.95)"
                    else:
                        pcol = "rgba(255,255,255,0.9)"

                    self.progress_label.setStyleSheet(
                        f"QLabel {{ color: {pcol}; font-size:18px; font-weight:800; }}"
                    )
                    self.progress_bar.setStyleSheet(
                        f"""
                        QProgressBar {{
                            background-color: rgba(255,255,255,0.08);
                            border: 0px; border-radius: 3px; height: 6px;
                        }}
                        QProgressBar::chunk {{
                            background-color: {pcol};
                            border-radius: 3px;
                        }}
                        """
                    )
                else:
                    self.progress_label.setText("--%")
                    self.progress_bar.setValue(0)
            else:
                self.delivery_label.setText("No delivery")
                self.cargo_label.setText("")
                self.distance_label.setText("--")
                self.progress_label.setText("--%")
                self.progress_bar.setValue(0)

        except Exception as e:
            print(f"オーバーレイ更新エラー: {e}")


class TelemetryDashboard(QMainWindow):
    """ETS2/ATSテレメトリーダッシュボード"""

    def __init__(self):
        super().__init__()
        self.settings = Settings()
        self.telemetry_reader: Optional[TelemetryReader] = None
        self.current_data: Dict[str, Any] = {}
        self.is_connected = False
        self.overlay_window: Optional[OverlayWindow] = None
        self.current_game_type = GameType.UNKNOWN
        self.game_config = None
        self.unit_converter = UnitConverter()
        self.init_ui()

    def init_ui(self):
        """UIを初期化"""
        self.setWindowTitle("Truck Simulator Telemetry Dashboard")
        self.setMinimumSize(700, 850)

        # スタイルシートを設定
        self.update_theme()

        # メニューバーを作成
        self.create_menu_bar()

        # 中央ウィジェットを作成
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # メインレイアウト
        main_layout = QVBoxLayout(central_widget)

        # 接続セクション
        connection_layout = QHBoxLayout()
        self.connection_label = QLabel("状態: 未接続")
        self.connection_label.setStyleSheet("font-size: 14px; font-weight: bold;")

        self.game_indicator = QLabel("ゲーム: ---")
        self.game_indicator.setStyleSheet("font-size: 14px; font-weight: bold;")

        self.connect_btn = QPushButton("ゲームに接続")
        self.connect_btn.clicked.connect(self.toggle_connection)

        # オーバーレイボタンを追加
        self.overlay_btn = QPushButton("オーバーレイ表示")
        self.overlay_btn.clicked.connect(self.toggle_overlay)
        self.overlay_btn.setEnabled(False)

        connection_layout.addWidget(self.connection_label)
        connection_layout.addWidget(self.game_indicator)
        connection_layout.addStretch()
        connection_layout.addWidget(self.overlay_btn)
        connection_layout.addWidget(self.connect_btn)
        main_layout.addLayout(connection_layout)

        # 車両情報グループ
        vehicle_group = QGroupBox("車両情報")
        vehicle_layout = QGridLayout()

        self.truck_label = QLabel("トラック: --")
        self.speed_label = QLabel("速度: --")
        self.speed_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        self.gear_label = QLabel("ギア: N")
        self.engine_rpm_label = QLabel("エンジン回転数: -- RPM")

        vehicle_layout.addWidget(self.truck_label, 0, 0)
        vehicle_layout.addWidget(self.speed_label, 0, 1)
        vehicle_layout.addWidget(self.gear_label, 1, 0)
        vehicle_layout.addWidget(self.engine_rpm_label, 1, 1)

        vehicle_group.setLayout(vehicle_layout)
        main_layout.addWidget(vehicle_group)

        # 燃料・休憩情報グループ
        fuel_rest_group = QGroupBox("燃料・休憩")
        fuel_rest_layout = QGridLayout()

        self.fuel_label = QLabel("燃料: --")
        self.fuel_progress = QProgressBar()
        self.fuel_progress.setTextVisible(True)
        self.fuel_range_label = QLabel("航続距離: --")

        self.rest_label = QLabel("次の休憩まで: --")
        self.rest_progress = QProgressBar()
        self.rest_progress.setTextVisible(True)

        fuel_rest_layout.addWidget(QLabel("燃料:"), 0, 0)
        fuel_rest_layout.addWidget(self.fuel_label, 0, 1)
        fuel_rest_layout.addWidget(self.fuel_progress, 1, 0, 1, 2)
        fuel_rest_layout.addWidget(self.fuel_range_label, 2, 0, 1, 2)
        fuel_rest_layout.addWidget(QLabel("休憩:"), 3, 0)
        fuel_rest_layout.addWidget(self.rest_label, 3, 1)
        fuel_rest_layout.addWidget(self.rest_progress, 4, 0, 1, 2)

        fuel_rest_group.setLayout(fuel_rest_layout)
        main_layout.addWidget(fuel_rest_group)

        # 配送情報グループ
        delivery_group = QGroupBox("配送情報")
        delivery_layout = QGridLayout()

        self.cargo_label = QLabel("積荷: --")
        self.cargo_mass_label = QLabel("積荷重量: --")
        self.source_label = QLabel("配送元: --")
        self.destination_label = QLabel("配送先: --")
        self.income_label = QLabel("報酬: --")

        delivery_layout.addWidget(self.cargo_label, 0, 0, 1, 2)
        delivery_layout.addWidget(self.cargo_mass_label, 1, 0, 1, 2)
        delivery_layout.addWidget(self.source_label, 2, 0, 1, 2)
        delivery_layout.addWidget(self.destination_label, 3, 0, 1, 2)
        delivery_layout.addWidget(self.income_label, 4, 0, 1, 2)

        delivery_group.setLayout(delivery_layout)
        main_layout.addWidget(delivery_group)

        # 進行状況グループ
        progress_group = QGroupBox("進行状況")
        progress_layout = QGridLayout()

        self.distance_label = QLabel("配送距離: --")
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(True)
        self.eta_label = QLabel("到着予定時間: --")
        self.damage_label = QLabel("貨物ダメージ: 0.0%")

        progress_layout.addWidget(self.distance_label, 0, 0, 1, 2)
        progress_layout.addWidget(self.progress_bar, 1, 0, 1, 2)
        progress_layout.addWidget(self.eta_label, 2, 0)
        progress_layout.addWidget(self.damage_label, 2, 1)

        progress_group.setLayout(progress_layout)
        main_layout.addWidget(progress_group)

        # ステータス情報グループ
        status_group = QGroupBox("車両ステータス")
        status_layout = QGridLayout()

        self.engine_label = QLabel("エンジン: 停止")
        self.electric_label = QLabel("電源: OFF")
        self.parking_brake_label = QLabel("パーキングブレーキ: --")
        self.cruise_control_label = QLabel("クルーズコントロール: OFF")
        self.lights_label = QLabel("ライト: OFF")
        self.wipers_label = QLabel("ワイパー: OFF")

        status_layout.addWidget(self.engine_label, 0, 0)
        status_layout.addWidget(self.electric_label, 0, 1)
        status_layout.addWidget(self.parking_brake_label, 1, 0)
        status_layout.addWidget(self.cruise_control_label, 1, 1)
        status_layout.addWidget(self.lights_label, 2, 0)
        status_layout.addWidget(self.wipers_label, 2, 1)

        status_group.setLayout(status_layout)
        main_layout.addWidget(status_group)

        # 警告情報グループ
        warning_group = QGroupBox("警告")
        warning_layout = QGridLayout()

        self.fuel_warning_label = QLabel("燃料警告: --")
        self.air_pressure_warning_label = QLabel("エア圧警告: --")
        self.oil_pressure_warning_label = QLabel("油圧警告: --")
        self.water_temp_warning_label = QLabel("水温警告: --")

        warning_layout.addWidget(self.fuel_warning_label, 0, 0)
        warning_layout.addWidget(self.air_pressure_warning_label, 0, 1)
        warning_layout.addWidget(self.oil_pressure_warning_label, 1, 0)
        warning_layout.addWidget(self.water_temp_warning_label, 1, 1)

        warning_group.setLayout(warning_layout)
        main_layout.addWidget(warning_group)

        # ステータスバーを設定
        self.statusBar().showMessage("「ゲームに接続」をクリックしてください")
        self.statusBar().setStyleSheet("background-color: #444; color: #e0e0e0;")

    def update_theme(self):
        """テーマを更新"""
        theme_color = "#4CAF50" if self.game_config else "#9E9E9E"
        accent_color = "#76d275" if self.game_config else "#BDBDBD"

        if self.game_config:
            theme_color = self.game_config.theme_color
            accent_color = self.game_config.accent_color

        self.setStyleSheet(
            f"""
            QMainWindow {{
                background-color: #2b2b2b;
            }}
            QWidget {{
                background-color: #2b2b2b;
            }}
            QLabel {{
                color: #e0e0e0;
                padding: 2px;
            }}
            QGroupBox {{
                color: #ffffff;
                border: 2px solid #555;
                border-radius: 5px;
                margin-top: 10px;
                font-weight: bold;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }}
            QProgressBar {{
                border: 2px solid #555;
                border-radius: 3px;
                text-align: center;
                background-color: #333;
                height: 20px;
            }}
            QProgressBar::chunk {{
                background-color: {theme_color};
                border-radius: 2px;
            }}
            QPushButton {{
                background-color: {theme_color};
                color: white;
                border: none;
                padding: 10px;
                border-radius: 4px;
                font-weight: bold;
                min-width: 120px;
            }}
            QPushButton:hover {{
                background-color: {accent_color};
            }}
            QPushButton:pressed {{
                background-color: #3d8b40;
            }}
            QPushButton:disabled {{
                background-color: #666;
            }}
            QMenuBar {{
                background-color: #333;
                color: #e0e0e0;
            }}
            QMenuBar::item:selected {{
                background-color: #555;
            }}
            QMenu {{
                background-color: #333;
                color: #e0e0e0;
            }}
            QMenu::item:selected {{
                background-color: #555;
            }}
            QCheckBox {{
                color: #e0e0e0;
            }}
            QComboBox {{
                background-color: #444;
                color: #e0e0e0;
                border: 1px solid #555;
                padding: 5px;
                min-width: 100px;
            }}
            QComboBox::drop-down {{
                border: none;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid #e0e0e0;
                margin-right: 5px;
            }}
            QTabWidget::pane {{
                border: 1px solid #555;
                background-color: #2b2b2b;
            }}
            QTabBar::tab {{
                background-color: #444;
                color: #e0e0e0;
                padding: 8px 16px;
                margin-right: 2px;
            }}
            QTabBar::tab:selected {{
                background-color: #555;
            }}
            .warning {{ color: #ff9800; }}
            .danger {{ color: #f44336; }}
            .success {{ color: #4CAF50; }}
        """
        )

    def on_game_detected(self, game_type: GameType):
        """ゲームが検出された時の処理"""
        self.current_game_type = game_type

        # ゲームに応じた設定を取得
        if game_type == GameType.ETS2:
            unit_settings = self.settings.ets2_units
        elif game_type == GameType.ATS:
            unit_settings = self.settings.ats_units
        else:
            unit_settings = UnitSettings()

        self.game_config = GameConfig(game_type, unit_settings)
        self.game_indicator.setText(f"ゲーム: {self.game_config.short_name}")

        # ゲームタイプに応じて色を変更
        if game_type == GameType.ETS2:
            self.game_indicator.setStyleSheet(
                "font-size: 14px; font-weight: bold; color: #4CAF50;"
            )
        elif game_type == GameType.ATS:
            self.game_indicator.setStyleSheet(
                "font-size: 14px; font-weight: bold; color: #2196F3;"
            )
        else:
            self.game_indicator.setStyleSheet(
                "font-size: 14px; font-weight: bold; color: #9E9E9E;"
            )

        # テーマを更新
        self.update_theme()

        # オーバーレイウィンドウのゲーム設定を更新
        if self.overlay_window:
            self.overlay_window.set_game_config(self.game_config)

        # ステータスバーに表示
        self.statusBar().showMessage(f"{self.game_config.name} を検出しました")

    def create_menu_bar(self):
        """メニューバーを作成"""
        menubar = self.menuBar()

        # ファイルメニュー
        file_menu = menubar.addMenu("ファイル")

        connect_action = QAction("接続", self)
        connect_action.triggered.connect(self.toggle_connection)
        file_menu.addAction(connect_action)

        file_menu.addSeparator()

        settings_action = QAction("単位設定...", self)
        settings_action.triggered.connect(self.show_settings)
        file_menu.addAction(settings_action)

        file_menu.addSeparator()

        exit_action = QAction("終了", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # ビューメニュー
        view_menu = menubar.addMenu("表示")

        always_on_top_action = QAction("常に最前面に表示", self)
        always_on_top_action.setCheckable(True)
        always_on_top_action.triggered.connect(self.toggle_always_on_top)
        view_menu.addAction(always_on_top_action)

        view_menu.addSeparator()

        overlay_action = QAction("オーバーレイウィンドウ", self)
        overlay_action.triggered.connect(self.toggle_overlay)
        view_menu.addAction(overlay_action)

        auto_hide_action = QAction("オーバーレイ自動非表示", self)
        auto_hide_action.setCheckable(True)
        auto_hide_action.setChecked(True)
        auto_hide_action.triggered.connect(self.toggle_auto_hide)
        view_menu.addAction(auto_hide_action)

        # ヘルプメニュー
        help_menu = menubar.addMenu("ヘルプ")

        about_action = QAction("このアプリについて", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

    def show_settings(self):
        """設定ダイアログを表示"""
        dialog = SettingsDialog(self.settings, self)
        if dialog.exec() == QDialog.Accepted:
            # 現在のゲームタイプに応じて設定を更新
            if self.current_game_type == GameType.ETS2:
                unit_settings = self.settings.ets2_units
            elif self.current_game_type == GameType.ATS:
                unit_settings = self.settings.ats_units
            else:
                return

            self.game_config = GameConfig(self.current_game_type, unit_settings)

            # オーバーレイウィンドウの設定も更新
            if self.overlay_window:
                self.overlay_window.set_game_config(self.game_config)

            # 現在のデータで表示を更新
            if self.current_data:
                self.update_display(self.current_data)

            self.statusBar().showMessage("設定を保存しました")

    def toggle_overlay(self):
        """オーバーレイウィンドウの表示/非表示を切り替え"""
        if self.overlay_window is None:
            self.overlay_window = OverlayWindow()
            if self.game_config:
                self.overlay_window.set_game_config(self.game_config)
            self.overlay_window.show()
            self.overlay_btn.setText("オーバーレイ非表示")
            # 現在のデータがあれば更新
            if self.current_data:
                self.overlay_window.update_data(self.current_data)
        else:
            # 自動非表示機能を無効にしてから閉じる
            self.overlay_window.auto_hide = False
            self.overlay_window.close()
            self.overlay_window = None
            self.overlay_btn.setText("オーバーレイ表示")

    def toggle_auto_hide(self, checked):
        """オーバーレイの自動非表示機能を切り替え"""
        if self.overlay_window:
            self.overlay_window.auto_hide = checked
            if checked:
                self.statusBar().showMessage("オーバーレイ自動非表示: ON")
            else:
                self.statusBar().showMessage("オーバーレイ自動非表示: OFF")
                # 自動非表示をOFFにした場合は表示する
                if not self.overlay_window.isVisible():
                    self.overlay_window.show()

    def toggle_always_on_top(self, checked):
        """常に最前面表示を切り替え"""
        if checked:
            self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        else:
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowStaysOnTopHint)
        self.show()

    def show_about(self):
        """アプリケーション情報を表示"""
        QMessageBox.about(
            self,
            "Truck Simulator Telemetry Dashboard",
            "Truck Simulator Telemetry Dashboard v2.0\n\n"
            "Euro Truck Simulator 2 および\n"
            "American Truck Simulator の\n"
            "テレメトリーデータをリアルタイムで表示する\n"
            "ダッシュボードアプリケーション\n\n"
            "対応ゲーム:\n"
            "• Euro Truck Simulator 2\n"
            "• American Truck Simulator\n\n"
            "© 2024",
        )

    def toggle_connection(self):
        """接続の開始/停止を切り替え"""
        if not self.is_connected:
            self.start_connection()
        else:
            self.stop_connection()

    def start_connection(self):
        """テレメトリーへの接続を開始"""
        self.connect_btn.setEnabled(False)
        self.connect_btn.setText("接続中...")
        self.statusBar().showMessage("ゲームに接続しています...")

        # 既存のリーダーを停止
        if self.telemetry_reader:
            self.telemetry_reader.stop()
            self.telemetry_reader.wait()

        # 新しいリーダーを開始
        self.telemetry_reader = TelemetryReader()
        self.telemetry_reader.data_updated.connect(self.update_display)
        self.telemetry_reader.error_occurred.connect(self.handle_error)
        self.telemetry_reader.connection_status.connect(self.on_connection_status)
        self.telemetry_reader.game_detected.connect(self.on_game_detected)
        self.telemetry_reader.start()

    def stop_connection(self):
        """接続を停止"""
        if self.telemetry_reader:
            self.telemetry_reader.stop()
            self.telemetry_reader.wait()

        self.is_connected = False
        self.connect_btn.setText("ゲームに接続")
        self.connect_btn.setEnabled(True)
        self.overlay_btn.setEnabled(False)
        self.connection_label.setText("状態: 未接続")
        self.connection_label.setStyleSheet(
            "font-size: 14px; font-weight: bold; color: #e0e0e0;"
        )
        self.game_indicator.setText("ゲーム: ---")
        self.game_indicator.setStyleSheet("font-size: 14px; font-weight: bold;")
        self.statusBar().showMessage("接続が切断されました")

        # オーバーレイウィンドウも閉じる
        if self.overlay_window:
            self.overlay_window.close()
            self.overlay_window = None
            self.overlay_btn.setText("オーバーレイ表示")

    def on_connection_status(self, connected: bool):
        """接続状態が変更された時の処理"""
        self.is_connected = connected
        if connected:
            self.connect_btn.setText("切断")
            self.connect_btn.setEnabled(True)
            self.overlay_btn.setEnabled(True)
            self.connection_label.setText("状態: 接続済み")
            self.connection_label.setStyleSheet(
                "font-size: 14px; font-weight: bold; color: #4CAF50;"
            )
            self.statusBar().showMessage("ゲームからデータを受信中...")
        else:
            self.connect_btn.setText("ゲームに接続")
            self.connect_btn.setEnabled(True)
            self.overlay_btn.setEnabled(False)
            self.connection_label.setText("状態: 未接続")
            self.connection_label.setStyleSheet(
                "font-size: 14px; font-weight: bold; color: #e0e0e0;"
            )

    def update_display(self, data: Dict[str, Any]):
        """表示を更新"""
        self.current_data = data

        if not self.game_config:
            return

        # オーバーレイウィンドウも更新
        if self.overlay_window:
            try:
                self.overlay_window.update_data(data)
            except RuntimeError:
                # ウィンドウが閉じられた場合
                self.overlay_window = None
                self.overlay_btn.setText("オーバーレイ表示")

        try:
            units = self.game_config.unit_settings

            # 車両情報
            truck_brand = data.get("truckBrand", "--")
            truck_name = data.get("truckName", "--")
            truck_full = f"{truck_brand} {truck_name}" if truck_brand != "--" else "--"
            self.truck_label.setText(f"トラック: {truck_full}")

            # 速度
            speed_mps = data.get("speed", 0)
            speed = self.unit_converter.convert_speed(
                speed_mps, "m/s", units.speed_unit
            )
            self.speed_label.setText(f"速度: {speed:.1f} {units.speed_unit}")

            # ギア
            gear = data.get("gear", 0)
            gear_text = "N" if gear == 0 else f"{gear}" if gear > 0 else f"R{abs(gear)}"
            self.gear_label.setText(f"ギア: {gear_text}")

            # エンジン回転数
            rpm = data.get("engineRpm", 0)
            max_rpm = data.get("engineRpmMax", 2000)
            rpm_percent = (rpm / max_rpm * 100) if max_rpm > 0 else 0
            rpm_color = (
                "#4CAF50"
                if rpm_percent < 80
                else "#ff9800" if rpm_percent < 90 else "#f44336"
            )
            self.engine_rpm_label.setText(f"エンジン回転数: {rpm:.0f} RPM")
            self.engine_rpm_label.setStyleSheet(f"color: {rpm_color};")

            # 燃料情報
            fuel = data.get("fuel", 0)
            fuel_capacity = data.get("fuelCapacity", 1)
            fuel_converted = self.unit_converter.convert_fuel(
                fuel, "L", units.fuel_unit
            )
            fuel_capacity_converted = self.unit_converter.convert_fuel(
                fuel_capacity, "L", units.fuel_unit
            )
            fuel_percent = (fuel / fuel_capacity * 100) if fuel_capacity > 0 else 0
            fuel_range = data.get("fuelRange", 0)
            fuel_range_converted = self.unit_converter.convert_distance(
                fuel_range, "km", units.distance_unit
            )

            self.fuel_label.setText(
                f"燃料: {fuel_converted:.1f} {units.fuel_unit} / {fuel_capacity_converted:.0f} {units.fuel_unit}"
            )
            self.fuel_range_label.setText(
                f"航続距離: {fuel_range_converted:.0f} {units.distance_unit}"
            )

            self.fuel_progress.setValue(int(fuel_percent))
            self.fuel_progress.setFormat(f"{fuel_percent:.1f}%")

            # 燃料レベルに応じて色を変更
            if fuel_percent < 15:
                self.fuel_progress.setStyleSheet(
                    "QProgressBar::chunk { background-color: #f44336; }"
                )
            elif fuel_percent < 30:
                self.fuel_progress.setStyleSheet(
                    "QProgressBar::chunk { background-color: #ff9800; }"
                )
            else:
                self.fuel_progress.setStyleSheet(
                    f"QProgressBar::chunk {{ background-color: {self.game_config.theme_color}; }}"
                )

            # 休憩情報
            rest_stop = data.get("restStop", 0)
            max_drive_time = 660  # 11時間（分）
            rest_percent = min(100, (rest_stop / max_drive_time * 100))
            hours = rest_stop // 60
            minutes = rest_stop % 60
            self.rest_label.setText(f"次の休憩まで: {hours}時間{minutes}分")
            self.rest_progress.setValue(int(rest_percent))
            self.rest_progress.setFormat(f"{rest_percent:.1f}%")

            # 配送情報
            cargo = data.get("cargo", "--")
            cargo_mass = data.get("cargoMass", 0)
            cargo_mass_converted = self.unit_converter.convert_weight(
                cargo_mass, "kg", units.weight_unit
            )

            self.cargo_label.setText(f"積荷: {cargo}")
            self.cargo_mass_label.setText(
                f"積荷重量: {cargo_mass_converted:.0f} {units.weight_unit}"
            )

            source_company = data.get("compSrc", "--")
            source_city = data.get("citySrc", "--")
            source = (
                f"{source_company} ({source_city})" if source_company != "--" else "--"
            )
            self.source_label.setText(f"配送元: {source}")

            dest_company = data.get("compDst", "--")
            dest_city = data.get("cityDst", "--")
            destination = (
                f"{dest_company} ({dest_city})" if dest_company != "--" else "--"
            )
            self.destination_label.setText(f"配送先: {destination}")

            income = data.get("jobIncome", 0)
            if income > 0:
                self.income_label.setText(f"報酬: {units.currency_symbol}{income:,}")
            else:
                self.income_label.setText("報酬: --")

            # 進行状況
            on_job = data.get("onJob", False)
            if on_job:
                route_distance = data.get("routeDistance", 0)
                route_distance_converted = self.unit_converter.convert_distance(
                    route_distance, "m", units.distance_unit
                )
                planned_distance_km = data.get("plannedDistanceKm", 0)
                planned_distance_converted = self.unit_converter.convert_distance(
                    planned_distance_km, "km", units.distance_unit
                )

                if planned_distance_converted > 0:
                    traveled = max(
                        0, planned_distance_converted - route_distance_converted
                    )
                    progress_percent = min(
                        100, (traveled / planned_distance_converted * 100)
                    )
                    self.distance_label.setText(
                        f"配送距離: {traveled:.1f} / {planned_distance_converted:.0f} {units.distance_unit}"
                    )
                    self.progress_bar.setValue(int(progress_percent))
                    self.progress_bar.setFormat(f"{progress_percent:.1f}%")

                    # ETA計算
                    if speed > 10 and route_distance_converted > 0:
                        eta_hours = route_distance_converted / speed
                        eta_h = int(eta_hours)
                        eta_m = int((eta_hours - eta_h) * 60)
                        self.eta_label.setText(f"到着予定: {eta_h}時間{eta_m}分")
                    else:
                        self.eta_label.setText("到着予定: 計算中...")
                else:
                    self.distance_label.setText("配送距離: --")
                    self.progress_bar.setValue(0)
                    self.eta_label.setText("到着予定: --")
            else:
                self.distance_label.setText("配送距離: 配送なし")
                self.progress_bar.setValue(0)
                self.progress_bar.setFormat("配送なし")
                self.eta_label.setText("到着予定: --")

            # 貨物ダメージ
            damage = data.get("cargoDamage", 0) * 100
            self.damage_label.setText(f"貨物ダメージ: {damage:.1f}%")
            if damage > 5:
                self.damage_label.setStyleSheet("color: #f44336;")
            elif damage > 2:
                self.damage_label.setStyleSheet("color: #ff9800;")
            else:
                self.damage_label.setStyleSheet("color: #4CAF50;")

            # ステータス
            engine_enabled = data.get("engineEnabled", False)
            self.engine_label.setText(
                f"エンジン: {'始動' if engine_enabled else '停止'}"
            )
            self.engine_label.setStyleSheet(
                f"color: {'{self.game_config.theme_color}' if engine_enabled else '#e0e0e0'};"
            )

            electric_enabled = data.get("electricEnabled", False)
            self.electric_label.setText(f"電源: {'ON' if electric_enabled else 'OFF'}")
            self.electric_label.setStyleSheet(
                f"color: {'{self.game_config.theme_color}' if electric_enabled else '#e0e0e0'};"
            )

            park_brake = data.get("parkBrake", False)
            self.parking_brake_label.setText(
                f"パーキングブレーキ: {'ON' if park_brake else 'OFF'}"
            )
            self.parking_brake_label.setStyleSheet(
                f"color: {'#ff9800' if park_brake else '#e0e0e0'};"
            )

            cruise_control = data.get("cruiseControl", False)
            self.cruise_control_label.setText(
                f"クルーズコントロール: {'ON' if cruise_control else 'OFF'}"
            )
            self.cruise_control_label.setStyleSheet(
                f"color: {'{self.game_config.theme_color}' if cruise_control else '#e0e0e0'};"
            )

            # ライト状態
            lights = []
            if data.get("lightsParking", False):
                lights.append("P")
            if data.get("lightsBeamLow", False):
                lights.append("Low")
            if data.get("lightsBeamHigh", False):
                lights.append("High")
            if data.get("lightsHazards", False):
                lights.append("ハザード")

            lights_text = ", ".join(lights) if lights else "OFF"
            self.lights_label.setText(f"ライト: {lights_text}")

            wipers = data.get("wipers", False)
            self.wipers_label.setText(f"ワイパー: {'ON' if wipers else 'OFF'}")

            # 警告
            fuel_warning = data.get("fuelWarning", False)
            self.fuel_warning_label.setText(
                f"燃料警告: {'⚠ 警告' if fuel_warning else 'OK'}"
            )
            self.fuel_warning_label.setStyleSheet(
                f"color: {'#f44336' if fuel_warning else '#4CAF50'};"
            )

            air_pressure_warning = data.get("airPressureWarning", False)
            self.air_pressure_warning_label.setText(
                f"エア圧警告: {'⚠ 警告' if air_pressure_warning else 'OK'}"
            )
            self.air_pressure_warning_label.setStyleSheet(
                f"color: {'#f44336' if air_pressure_warning else '#4CAF50'};"
            )

            oil_pressure_warning = data.get("oilPressureWarning", False)
            self.oil_pressure_warning_label.setText(
                f"油圧警告: {'⚠ 警告' if oil_pressure_warning else 'OK'}"
            )
            self.oil_pressure_warning_label.setStyleSheet(
                f"color: {'#f44336' if oil_pressure_warning else '#4CAF50'};"
            )

            water_temp_warning = data.get("waterTemperatureWarning", False)
            self.water_temp_warning_label.setText(
                f"水温警告: {'⚠ 警告' if water_temp_warning else 'OK'}"
            )
            self.water_temp_warning_label.setStyleSheet(
                f"color: {'#f44336' if water_temp_warning else '#4CAF50'};"
            )

            self.statusBar().showMessage("データ受信中...")

        except Exception as e:
            self.handle_error(f"表示更新エラー: {e}")

    def handle_error(self, error_msg: str):
        """エラーを処理"""
        self.statusBar().showMessage(f"エラー: {error_msg}")

    def closeEvent(self, event):
        """ウィンドウを閉じる際の処理"""
        # オーバーレイウィンドウも閉じる
        if self.overlay_window:
            self.overlay_window.auto_hide = False  # 自動非表示を無効化
            self.overlay_window.close()

        if self.telemetry_reader:
            self.telemetry_reader.stop()
            self.telemetry_reader.wait()
        event.accept()


def main():
    """メイン関数"""
    app = QApplication(sys.argv)

    # ダークテーマを設定
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(43, 43, 43))
    palette.setColor(QPalette.WindowText, Qt.white)
    palette.setColor(QPalette.Base, QColor(45, 45, 45))
    palette.setColor(QPalette.AlternateBase, QColor(60, 60, 60))
    palette.setColor(QPalette.ToolTipBase, Qt.white)
    palette.setColor(QPalette.ToolTipText, Qt.white)
    palette.setColor(QPalette.Text, Qt.white)
    palette.setColor(QPalette.Button, QColor(45, 45, 45))
    palette.setColor(QPalette.ButtonText, Qt.white)
    palette.setColor(QPalette.BrightText, Qt.red)
    palette.setColor(QPalette.Link, QColor(42, 130, 218))
    palette.setColor(QPalette.Highlight, QColor(42, 130, 218))
    palette.setColor(QPalette.HighlightedText, Qt.black)
    app.setPalette(palette)

    # ダッシュボードを表示
    dashboard = TelemetryDashboard()
    dashboard.show()

    # 自動接続（オプション）
    if "--auto-connect" in sys.argv:
        dashboard.start_connection()

    # 自動オーバーレイ表示（オプション）
    if "--show-overlay" in sys.argv:
        dashboard.toggle_overlay()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
