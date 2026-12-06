# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""
FMI 3.0 Co-Simulation GUI Application

PySide6-based graphical interface for FMI simulation with real-time plotting.
Modern dark theme with gradient effects and smooth animations.
"""

import argparse
import math
import os
import sys
from collections import deque

import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PySide6.QtCore import QLocale, Qt, QThread, QTime, QTimer, Signal
from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QDoubleSpinBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QSplitter,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from kirimasim_fmi import FmuInstance
from kirimasim_fmi.gui import i18n
from kirimasim_fmi.gui.i18n import tr

# Calm Dark Theme Stylesheet (VS Code inspired)
DARK_THEME_STYLE = """
QMainWindow {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                stop:0 #1e1e1e, stop:0.5 #252526, stop:1 #2d2d30);
}

QWidget {
    background-color: transparent;
    color: #cccccc;
    font-family: "Segoe UI", "Roboto", "Ubuntu", sans-serif;
    font-size: 10pt;
}

QGroupBox {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 rgba(45, 45, 48, 200),
                                stop:1 rgba(37, 37, 38, 200));
    border: 1px solid rgba(80, 80, 80, 150);
    border-radius: 8px;
    margin-top: 12px;
    padding: 15px;
    font-weight: bold;
    color: #9cdcfe;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 5px 15px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                stop:0 #3794ff, stop:1 #0e639c);
    border-radius: 6px;
    color: white;
    font-size: 11pt;
}

QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #4a5568, stop:1 #2d3748);
    color: #e0e0e0;
    border: 1px solid #4a5568;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 500;
    font-size: 10pt;
    min-height: 30px;
}

QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #5a6578, stop:1 #3d4758);
    border: 1px solid #5a6578;
}

QPushButton:pressed {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #3a4558, stop:1 #2d3748);
}

QPushButton:disabled {
    background: #3a3a3a;
    color: #6a6a6a;
    border: 1px solid #4a4a4a;
}

QPushButton#startButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #48bb78, stop:1 #38a169);
    border: 1px solid #48bb78;
}

QPushButton#startButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #58cb88, stop:1 #48b179);
    border: 1px solid #58cb88;
}

QPushButton#stopButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #e53e3e, stop:1 #c53030);
    border: 1px solid #e53e3e;
}

QPushButton#stopButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #f54e4e, stop:1 #d54040);
    border: 1px solid #f54e4e;
}

QPushButton#clearButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #3182ce, stop:1 #2c5282);
    border: 1px solid #3182ce;
}

QLineEdit, QDoubleSpinBox, QSpinBox {
    background-color: #2d2d30;
    border: 1px solid #4a4a4a;
    border-radius: 4px;
    padding: 6px;
    color: #cccccc;
    selection-background-color: #264f78;
}

QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus {
    border: 1px solid #007acc;
    background-color: #3a3a3a;
}

QTextEdit {
    background-color: #1e1e1e;
    border: 1px solid #4a4a4a;
    border-radius: 6px;
    padding: 8px;
    color: #cccccc;
    selection-background-color: #264f78;
}

QTableWidget {
    background-color: #252526;
    border: 1px solid #4a4a4a;
    border-radius: 6px;
    gridline-color: #3a3a3a;
    color: #cccccc;
}

QTableWidget::item {
    padding: 6px;
    border-bottom: 1px solid #3a3a3a;
}

QTableWidget::item:selected {
    background-color: #264f78;
}

QHeaderView::section {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #3a3a3a, stop:1 #2d2d30);
    color: #9cdcfe;
    padding: 6px;
    border: none;
    border-right: 1px solid #4a4a4a;
    border-bottom: 1px solid #4a4a4a;
    font-weight: bold;
}

QLabel {
    color: #aaaaaa;
    font-size: 9pt;
}

QProgressBar {
    border: 1px solid #4a4a4a;
    border-radius: 6px;
    background-color: #2d2d30;
    text-align: center;
    color: white;
    font-weight: 500;
}

QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                stop:0 #007acc, stop:1 #0e639c);
    border-radius: 4px;
}

QStatusBar {
    background: #252526;
    color: #9cdcfe;
    border-top: 1px solid #4a4a4a;
}

QSplitter::handle {
    background: #4a4a4a;
}

QSplitter::handle:hover {
    background: #5a5a5a;
}
"""


class SimulationThread(QThread):
    """Background thread for running FMI simulation"""

    # Signals
    log_signal = Signal(str, str)  # (level, message)
    progress_signal = Signal(float, dict)  # (time, variables)
    progress_percent_signal = Signal(int)  # progress percentage
    finished_signal = Signal(bool, str)  # (success, message)

    def __init__(self, config: dict):
        super().__init__()
        self.config = config
        self.running = True

    def run(self):
        """Execute simulation in background thread"""
        fmu = None
        try:
            self.log_signal.emit("INFO", "🚀 " + tr("Starting the simulation..."))

            # Checked before anything is sent to the backend
            if not self.config['step_size'] > 0.0:
                raise ValueError(tr("The step size must be greater than 0"))

            # Create FMU instance
            fmu = FmuInstance(
                server_address=self.config['server_address'],
                instance_name=self.config['instance_name'],
                logging_on=False
            )

            # Connect
            address = self.config['server_address']
            self.log_signal.emit("INFO", "🔗 " + tr("Connecting to {address}").format(address=address))
            fmu.connect()
            self.log_signal.emit("INFO", "✅ " + tr("Connected"))

            # Initialize
            fmu.instantiate_co_simulation()
            fmu.setup_experiment(
                start_time=self.config['start_time'],
                stop_time=self.config['stop_time'],
                tolerance=self.config['tolerance']
            )

            # Set initial values if provided
            if self.config.get('initial_real'):
                for vr, val in self.config['initial_real'].items():
                    fmu.set_real([vr], [val])

            fmu.enter_initialization_mode()
            fmu.exit_initialization_mode()

            self.log_signal.emit("INFO", "⚙️ " + tr("Initialized"))

            # Simulation loop. The communication points are
            # start_time + n * step_size, and the last one is stop_time:
            # adding step_size to the time each step adds up rounding
            # errors and would step past stop_time, which FMI 3.0.2 makes
            # an error. The last step is shorter if step_size does not
            # divide the interval.
            start_time = self.config['start_time']
            stop_time = self.config['stop_time']
            step_size = self.config['step_size']
            current_time = start_time

            step_count = 0
            total_steps = (max(1, math.ceil((stop_time - start_time) / step_size - 1e-9))
                           if stop_time > start_time else 0)

            while step_count < total_steps and self.running:
                next_time = (stop_time if step_count + 1 == total_steps
                             else start_time + (step_count + 1) * step_size)

                # Execute step
                status, event, terminate, early_ret, last_time = fmu.do_step(
                    current_time=current_time,
                    step_size=next_time - current_time,
                    early_return_allowed=False
                )

                current_time = next_time
                step_count += 1

                # Update progress percentage
                progress_pct = step_count * 100 // total_steps
                self.progress_percent_signal.emit(progress_pct)

                # Get variables for monitoring
                variables = {}
                try:
                    # Get Real variables
                    real_vrs = self.config.get('monitor_real', [0, 1])
                    real_vals = fmu.get_real(real_vrs)
                    for vr, val in zip(real_vrs, real_vals):
                        variables[f'Real[{vr}]'] = val

                    # Get Int32 variables
                    int_vrs = self.config.get('monitor_int32', [10])
                    int_vals = fmu.get_int32(int_vrs)
                    for vr, val in zip(int_vrs, int_vals):
                        variables[f'Int32[{vr}]'] = val

                    # Get Boolean variables
                    bool_vrs = self.config.get('monitor_boolean', [20])
                    bool_vals = fmu.get_boolean(bool_vrs)
                    for vr, val in zip(bool_vrs, bool_vals):
                        variables[f'Boolean[{vr}]'] = val

                except Exception:
                    pass  # Variables might not exist

                # Emit progress
                self.progress_signal.emit(current_time, variables)

                # Log every N steps
                if step_count % 10 == 0:
                    self.log_signal.emit("DEBUG",
                        f"📊 Step {step_count}/{total_steps}: t={current_time:.3f}")

                # The step that asks to terminate was made: it is shown above.
                if terminate:
                    self.log_signal.emit("INFO", "🛑 " + tr("The FMU asked to terminate"))
                    break

            # Cleanup
            fmu.terminate()
            fmu.free_instance()
            fmu.disconnect()

            if self.running:
                self.finished_signal.emit(True,
                    "✨ " + tr("Simulation finished ({steps} steps)").format(steps=step_count))
            else:
                self.finished_signal.emit(False, "⏸️ " + tr("Simulation stopped"))

        except Exception as e:
            message = "❌ " + tr("Error: {error}").format(error=e)
            self.log_signal.emit("ERROR", message)
            self.finished_signal.emit(False, message)

        finally:
            # After an error, free the instance and close the channel, so
            # that no instance is left on the backend. After a normal run
            # both are already done, and this does nothing.
            if fmu is not None:
                try:
                    if fmu.instance_id is not None:
                        fmu.free_instance()
                except Exception as e:
                    self.log_signal.emit("WARNING", "⚠️ " + tr("Cannot free the instance: {error}").format(error=e))
                finally:
                    fmu.disconnect()

    def stop(self):
        """Stop simulation"""
        self.running = False


class PlotWidget(QWidget):
    """Real-time plotting widget using matplotlib with dark theme"""

    def __init__(self, parent=None):
        super().__init__(parent)

        # Set matplotlib dark theme
        plt.style.use('dark_background')

        # Create matplotlib figure with dark background
        self.figure = Figure(figsize=(8, 6), facecolor='#1a1a2e')
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setStyleSheet("background-color: transparent;")

        # Layout
        layout = QVBoxLayout()
        layout.addWidget(self.canvas)
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)

        # Data storage
        self.max_points = 1000
        self.time_data = deque(maxlen=self.max_points)
        self.var_data = {}  # {var_name: deque}

        # Create subplots with dark theme
        self.ax1 = self.figure.add_subplot(211, facecolor='#16213e')
        self.ax2 = self.figure.add_subplot(212, facecolor='#16213e')

        self._setup_axes(self.ax1, 'Real Variables', '#667eea')
        self._setup_axes(self.ax2, 'Other Variables', '#764ba2')

        self.figure.tight_layout(pad=2.0)
        self.canvas.draw()

    def _setup_axes(self, ax, ylabel, color):
        """Setup axes with modern dark theme styling"""
        ax.set_xlabel('Time [s]', color='#a0d8f1', fontsize=10, fontweight='bold')
        ax.set_ylabel(ylabel, color=color, fontsize=10, fontweight='bold')
        ax.grid(True, alpha=0.2, color='#4a5568', linestyle='--', linewidth=0.5)
        ax.spines['bottom'].set_color('#4a5568')
        ax.spines['top'].set_color('#4a5568')
        ax.spines['left'].set_color('#4a5568')
        ax.spines['right'].set_color('#4a5568')
        ax.tick_params(colors='#a0d8f1', labelsize=9)

    def add_data_point(self, time: float, variables: dict):
        """Add new data point and update plot"""
        self.time_data.append(time)

        for var_name, value in variables.items():
            if var_name not in self.var_data:
                self.var_data[var_name] = deque(maxlen=self.max_points)
            self.var_data[var_name].append(value)

    def update_plot(self):
        """Redraw the plot with current data"""
        if len(self.time_data) == 0:
            return

        # Clear axes
        self.ax1.clear()
        self.ax2.clear()

        # Calm color palette (pastel tones)
        colors_real = ['#66b3ff', '#99d98c', '#ffb347', '#b19cd9']
        colors_other = ['#ff8fa3', '#74c0fc', '#ffd93d', '#a7c957']

        # Plot Real variables on ax1
        color_idx = 0
        for var_name, data in self.var_data.items():
            if var_name.startswith('Real'):
                color = colors_real[color_idx % len(colors_real)]
                self.ax1.plot(list(self.time_data), list(data),
                             label=var_name, color=color, linewidth=1.5, alpha=0.85)
                color_idx += 1

        # Plot other variables on ax2
        color_idx = 0
        for var_name, data in self.var_data.items():
            if not var_name.startswith('Real'):
                color = colors_other[color_idx % len(colors_other)]
                self.ax2.plot(list(self.time_data), list(data),
                             label=var_name, color=color, linewidth=1.5, alpha=0.85,
                             marker='o', markersize=2, markevery=10)
                color_idx += 1

        # Configure axes
        self._setup_axes(self.ax1, 'Real Variables', '#66b3ff')
        self._setup_axes(self.ax2, 'Other Variables', '#ff8fa3')

        # Legends with modern styling
        if self.ax1.get_legend_handles_labels()[0]:
            self.ax1.legend(loc='upper right', fontsize=8, framealpha=0.9,
                          facecolor='#1e1e1e', edgecolor='#4a4a4a')
        if self.ax2.get_legend_handles_labels()[0]:
            self.ax2.legend(loc='upper right', fontsize=8, framealpha=0.9,
                          facecolor='#1e1e1e', edgecolor='#4a4a4a')

        self.figure.tight_layout(pad=2.0)
        self.canvas.draw()

    def clear(self):
        """Clear all data"""
        self.time_data.clear()
        self.var_data.clear()
        self.ax1.clear()
        self.ax2.clear()
        self._setup_axes(self.ax1, 'Real Variables', '#66b3ff')
        self._setup_axes(self.ax2, 'Other Variables', '#ff8fa3')
        self.canvas.draw()


class FmiMainWindow(QMainWindow):
    """Main window for FMI GUI application with modern dark theme"""

    def __init__(self):
        super().__init__()
        self.simulation_thread = None
        self.plot_update_timer = QTimer()
        self.plot_update_timer.timeout.connect(self.update_plot_display)

        self.init_ui()

    def init_ui(self):
        """Initialize user interface"""
        self.setWindowTitle('⚡ FMI 3.0 Co-Simulation Studio')
        self.setGeometry(100, 100, 1600, 950)

        # Apply dark theme stylesheet
        self.setStyleSheet(DARK_THEME_STYLE)

        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)

        # Left panel (controls)
        left_panel = self.create_control_panel()

        # Right panel (plot and log)
        right_panel = self.create_display_panel()

        # Add to main layout with splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([450, 1150])

        main_layout.addWidget(splitter)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_label = QLabel("🔵 " + tr("Ready"))
        self.status_bar.addWidget(self.status_label)

        # Progress bar in status bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(200)
        self.progress_bar.setValue(0)
        self.status_bar.addPermanentWidget(self.progress_bar)

    def create_control_panel(self) -> QWidget:
        """Create control panel with settings"""
        panel = QWidget()
        layout = QVBoxLayout()
        panel.setLayout(layout)

        # Title label with icon
        title_label = QLabel("⚙️ " + tr("Control panel"))
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: #a0d8f1; padding: 10px;")
        layout.addWidget(title_label)

        # Connection settings
        conn_group = QGroupBox("🔗 " + tr("Connection"))
        conn_layout = QGridLayout()

        conn_layout.addWidget(QLabel(tr("Server address:")), 0, 0)
        self.server_input = QLineEdit("localhost:50051")
        conn_layout.addWidget(self.server_input, 0, 1)

        conn_layout.addWidget(QLabel(tr("Instance name:")), 1, 0)
        self.instance_input = QLineEdit("gui_sim")
        conn_layout.addWidget(self.instance_input, 1, 1)

        conn_group.setLayout(conn_layout)
        layout.addWidget(conn_group)

        # Simulation parameters
        sim_group = QGroupBox("🎮 " + tr("Simulation"))
        sim_layout = QGridLayout()

        sim_layout.addWidget(QLabel(tr("Start time [s]:")), 0, 0)
        self.start_time_input = QDoubleSpinBox()
        self.start_time_input.setValue(0.0)
        self.start_time_input.setDecimals(3)
        sim_layout.addWidget(self.start_time_input, 0, 1)

        sim_layout.addWidget(QLabel(tr("Stop time [s]:")), 1, 0)
        self.stop_time_input = QDoubleSpinBox()
        self.stop_time_input.setValue(10.0)
        self.stop_time_input.setMaximum(10000.0)
        self.stop_time_input.setDecimals(3)
        sim_layout.addWidget(self.stop_time_input, 1, 1)

        sim_layout.addWidget(QLabel(tr("Step size [s]:")), 2, 0)
        self.step_size_input = QDoubleSpinBox()
        self.step_size_input.setDecimals(4)
        self.step_size_input.setMinimum(0.0001)  # a step must be > 0
        self.step_size_input.setValue(0.1)
        self.step_size_input.setSingleStep(0.01)
        sim_layout.addWidget(self.step_size_input, 2, 1)

        sim_layout.addWidget(QLabel(tr("Tolerance:")), 3, 0)
        self.tolerance_input = QDoubleSpinBox()
        # Decimals first: with the default two, setValue(1e-6) rounds to 0.0.
        self.tolerance_input.setDecimals(9)
        self.tolerance_input.setValue(1e-6)
        self.tolerance_input.setSingleStep(1e-7)
        self.tolerance_input.setMaximum(1.0)
        sim_layout.addWidget(self.tolerance_input, 3, 1)

        sim_group.setLayout(sim_layout)
        layout.addWidget(sim_group)

        # Control buttons with icons
        button_layout = QVBoxLayout()
        button_layout.setSpacing(10)

        self.start_button = QPushButton("▶ " + tr("Start"))
        self.start_button.setObjectName("startButton")
        self.start_button.clicked.connect(self.start_simulation)
        button_layout.addWidget(self.start_button)

        self.stop_button = QPushButton("■ " + tr("Stop"))
        self.stop_button.setObjectName("stopButton")
        self.stop_button.clicked.connect(self.stop_simulation)
        self.stop_button.setEnabled(False)
        button_layout.addWidget(self.stop_button)

        self.clear_button = QPushButton("✕ " + tr("Clear"))
        self.clear_button.setObjectName("clearButton")
        self.clear_button.clicked.connect(self.clear_display)
        button_layout.addWidget(self.clear_button)

        layout.addLayout(button_layout)

        # Variable monitor table
        var_group = QGroupBox("📊 " + tr("Variables"))
        var_layout = QVBoxLayout()

        self.var_table = QTableWidget(0, 2)
        self.var_table.setHorizontalHeaderLabels([tr("Name"), tr("Value")])
        self.var_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.var_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        var_layout.addWidget(self.var_table)

        var_group.setLayout(var_layout)
        layout.addWidget(var_group)

        layout.addStretch()

        return panel

    def create_display_panel(self) -> QWidget:
        """Create display panel with plot and log"""
        panel = QWidget()
        layout = QVBoxLayout()
        panel.setLayout(layout)

        # Plot widget
        plot_label = QLabel("📈 " + tr("Live plot"))
        plot_label_font = QFont()
        plot_label_font.setPointSize(12)
        plot_label_font.setBold(True)
        plot_label.setFont(plot_label_font)
        plot_label.setStyleSheet("color: #a0d8f1; padding: 5px;")
        layout.addWidget(plot_label)

        self.plot_widget = PlotWidget()
        layout.addWidget(self.plot_widget, stretch=3)

        # Log display
        log_group = QGroupBox("📝 " + tr("Log"))
        log_layout = QVBoxLayout()

        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        self.log_display.setMaximumHeight(220)
        font = QFont("Consolas", 9)
        self.log_display.setFont(font)

        log_layout.addWidget(self.log_display)
        log_group.setLayout(log_layout)

        layout.addWidget(log_group, stretch=1)

        return panel

    def start_simulation(self):
        """Start simulation in background thread"""
        # Disable start button
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.status_label.setText("🟢 " + tr("Running..."))
        self.progress_bar.setValue(0)

        # Clear previous data
        self.plot_widget.clear()
        self.var_table.setRowCount(0)

        # Prepare configuration
        config = {
            'server_address': self.server_input.text(),
            'instance_name': self.instance_input.text(),
            'start_time': self.start_time_input.value(),
            'stop_time': self.stop_time_input.value(),
            'step_size': self.step_size_input.value(),
            'tolerance': self.tolerance_input.value(),
            'monitor_real': [0, 1],
            'monitor_int32': [10],
            'monitor_boolean': [20],
        }

        # Create and start simulation thread
        self.simulation_thread = SimulationThread(config)
        self.simulation_thread.log_signal.connect(self.append_log)
        self.simulation_thread.progress_signal.connect(self.update_progress)
        self.simulation_thread.progress_percent_signal.connect(self.update_progress_bar)
        self.simulation_thread.finished_signal.connect(self.simulation_finished)
        self.simulation_thread.start()

        # Start plot update timer
        self.plot_update_timer.start(100)  # Update every 100ms

        self.append_log("INFO", "🚀 " + tr("Simulation started"))

    def closeEvent(self, event):
        """Stop a running simulation before the window closes

        Otherwise the thread keeps stepping, its instance is never freed,
        and Qt aborts the process when the running QThread is destroyed.
        The thread stops after its current step, then terminates and frees
        its instance.
        """
        if self.simulation_thread is not None and self.simulation_thread.isRunning():
            self.simulation_thread.stop()
            self.simulation_thread.wait()
        self.plot_update_timer.stop()
        super().closeEvent(event)

    def stop_simulation(self):
        """Stop running simulation"""
        if self.simulation_thread and self.simulation_thread.isRunning():
            self.simulation_thread.stop()
            self.append_log("INFO", "⏸️ " + tr("Stop requested"))
            self.status_label.setText("🟡 " + tr("Stopping..."))

    def simulation_finished(self, success: bool, message: str):
        """Called when simulation finishes"""
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.plot_update_timer.stop()

        # Final plot update
        self.plot_widget.update_plot()

        if success:
            self.status_label.setText("🔵 " + tr("Ready"))
            self.progress_bar.setValue(100)
        else:
            self.status_label.setText("🔴 " + tr("Error"))

        level = "INFO" if success else "ERROR"
        self.append_log(level, message)

    def update_progress(self, time: float, variables: dict):
        """Update progress display"""
        # Add data to plot
        self.plot_widget.add_data_point(time, variables)

        # Update variable table
        self.var_table.setRowCount(len(variables))
        for i, (var_name, value) in enumerate(variables.items()):
            self.var_table.setItem(i, 0, QTableWidgetItem(var_name))
            if isinstance(value, float):
                self.var_table.setItem(i, 1, QTableWidgetItem(f"{value:.6f}"))
            else:
                self.var_table.setItem(i, 1, QTableWidgetItem(str(value)))

    def update_progress_bar(self, percentage: int):
        """Update progress bar"""
        self.progress_bar.setValue(percentage)

    def update_plot_display(self):
        """Periodic plot update"""
        self.plot_widget.update_plot()

    def append_log(self, level: str, message: str):
        """Append message to log display"""
        timestamp = QTime.currentTime().toString("hh:mm:ss.zzz")
        formatted = f"[{timestamp}] {level:5s} - {message}"

        # Color coding with modern colors
        if level == "ERROR":
            formatted = f'<span style="color: #ff6b9d;">{formatted}</span>'
        elif level == "WARNING":
            formatted = f'<span style="color: #feca57;">{formatted}</span>'
        elif level == "DEBUG":
            formatted = f'<span style="color: #778899;">{formatted}</span>'
        else:
            formatted = f'<span style="color: #a0d8f1;">{formatted}</span>'

        self.log_display.append(formatted)

        # Auto-scroll to bottom
        cursor = self.log_display.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.log_display.setTextCursor(cursor)

    def clear_display(self):
        """Clear all displays"""
        self.plot_widget.clear()
        self.log_display.clear()
        self.var_table.setRowCount(0)
        self.progress_bar.setValue(0)
        self.append_log("INFO", "🗑️ " + tr("Display cleared"))


# Fix HiDPI scaling issues - disable auto scaling to prevent large cursor.
# QT_AUTO_SCREEN_SCALE_FACTOR is Qt 5's; QT_ENABLE_HIGHDPI_SCALING is the
# Qt 6 variable that replaces Qt 5's AA_DisableHighDpiScaling attribute.
# XCURSOR_SIZE is the X11 cursor size (for WSL2/Linux).
DISPLAY_DEFAULTS = {
    "QT_AUTO_SCREEN_SCALE_FACTOR": "0",
    "QT_ENABLE_HIGHDPI_SCALING": "0",
    "QT_SCALE_FACTOR": "1.0",
    "QT_FONT_DPI": "96",  # Standard DPI
    "XCURSOR_SIZE": "24",  # Standard cursor size
}


def set_display_defaults(environ=os.environ):
    """Set DISPLAY_DEFAULTS, but only the variables the user has not set

    A user whose screen needs scaling can still set them, for example
    QT_SCALE_FACTOR=2, before starting the GUI.
    """
    for name, value in DISPLAY_DEFAULTS.items():
        environ.setdefault(name, value)


def parse_arguments(argv, locale_name):
    """(language, Qt's arguments) from the arguments after the command name

    Without --lang, the language is that of the locale named locale_name:
    Japanese for Japanese, English otherwise. Arguments that are not the
    GUI's own are left for Qt, such as -style.
    """
    parser = argparse.ArgumentParser(
        prog="kirimasim-fmi-gui",
        description="Run one FMU instance on a backend server and plot its variables.")
    parser.add_argument("--lang", choices=i18n.LANGUAGES,
                        help="the language of the window: en (English) or ja (Japanese); "
                             "by default Japanese if the system's locale is Japanese, and English otherwise")
    args, qt_arguments = parser.parse_known_args(argv)
    return args.lang or i18n.language_of_locale(locale_name), qt_arguments


def main(argv=None):
    """Main entry point"""
    language, qt_arguments = parse_arguments(sys.argv[1:] if argv is None else argv, QLocale.system().name())
    i18n.set_language(language)
    set_display_defaults()

    # Disable high DPI scaling completely
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_Use96Dpi, True)

    app = QApplication([sys.argv[0], *qt_arguments])
    app.setStyle('Fusion')  # Modern style base

    # Set application-wide font with standard size
    app_font = QFont("Segoe UI", 9)
    app.setFont(app_font)

    window = FmiMainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == '__main__':
    main()
