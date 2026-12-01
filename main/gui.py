import sys
from dataclasses import fields

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout,
                               QGridLayout, QLabel, QSlider,
                               QDoubleSpinBox, QPushButton, QCheckBox,
                               QScrollArea, QFileDialog, QMessageBox)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

from geometry import (PintleParams, Line, build_profile, axis_line,
                      arc_points, validate)
from export_dxf import generate_pintle_dxf

# name: (minimum, maximum) in mm
RANGES = {
    "D_shaft": (1, 50), "D_tip": (2, 80), "H_tip_cyl": (0.1, 20),
    "H_slot": (0.1, 10), "W_annulus": (0.1, 10), "T_post": (0.5, 10),
    "L_post": (5, 150), "W_fuel": (0.1, 10), "T_wall": (0.5, 20),
    "L_wall": (5, 200),
}
STEPS_PER_MM = 100            # slider resolution: 0.01 mm
COLORS = {"PINTLE": "tab:red", "POST": "tab:blue", "WALL": "tab:green",
          "AXIS": "grey"}


class ParamRow:

    def __init__(self, name, value, lo, hi, on_change):
        self.label = QLabel(name)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(int(lo * STEPS_PER_MM), int(hi * STEPS_PER_MM))
        self.spin = QDoubleSpinBox()
        self.spin.setRange(lo, hi)
        self.spin.setDecimals(2)
        self.spin.setSingleStep(0.1)
        self.spin.setSuffix(" mm")
        self.on_change = on_change

        self.set_value(value)
        self.slider.valueChanged.connect(self._slider_moved)
        self.spin.valueChanged.connect(self._spin_changed)

    def set_value(self, v):
        self.slider.blockSignals(True)
        self.spin.blockSignals(True)
        self.slider.setValue(round(v * STEPS_PER_MM))
        self.spin.setValue(v)
        self.slider.blockSignals(False)
        self.spin.blockSignals(False)

    def _slider_moved(self, i):
        self.set_value(i / STEPS_PER_MM)
        self.on_change()

    def _spin_changed(self, v):
        self.set_value(v)
        self.on_change()

    def value(self):
        return self.spin.value()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pintle Injector Designer")
        self.resize(1200, 750)

        # ---- left: matplotlib canvas ----
        self.figure = Figure()
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.ax = self.figure.add_subplot(111)

        # ---- right: sidebar with one row per parameter ----
        sidebar = QWidget()
        grid = QGridLayout(sidebar)
        defaults = PintleParams()
        self.rows = {}
        for r, f in enumerate(fields(PintleParams)):
            lo, hi = RANGES[f.name]
            row = ParamRow(f.name, getattr(defaults, f.name), lo, hi,
                           self.update_plot)
            grid.addWidget(row.label, r, 0)
            grid.addWidget(row.slider, r, 1)
            grid.addWidget(row.spin, r, 2)
            self.rows[f.name] = row

        n = len(self.rows)
        self.full_box = QCheckBox("Full cross-section")
        self.full_box.toggled.connect(self.update_plot)
        grid.addWidget(self.full_box, n, 0, 1, 3)
        self.derived = QLabel()
        grid.addWidget(self.derived, n + 1, 0, 1, 3)
        self.status = QLabel()
        self.status.setWordWrap(True)
        grid.addWidget(self.status, n + 2, 0, 1, 3)
        export_btn = QPushButton("Export DXF...")
        export_btn.clicked.connect(self.export)
        grid.addWidget(export_btn, n + 3, 0, 1, 3)
        grid.setRowStretch(n + 4, 1)

        scroll = QScrollArea()
        scroll.setWidget(sidebar)
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(420)

        # ---- put both halves side by side ----
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.addWidget(self.canvas, stretch=3)
        layout.addWidget(scroll, stretch=1)
        self.setCentralWidget(central)

        self.update_plot()

    def current_params(self) -> PintleParams:
        return PintleParams(**{k: r.value() for k, r in self.rows.items()})

    def update_plot(self):
        p = self.current_params()
        errors = validate(p)
        self.ax.clear()
        if errors:
            self.status.setText("<b style='color:red'>" +
                                "<br>".join(errors) + "</b>")
        else:
            self.status.setText("Geometry OK")
            half = not self.full_box.isChecked()
            for s in build_profile(p, half) + [axis_line(p)]:
                if isinstance(s, Line):
                    xs = [s.start[0], s.end[0]]
                    ys = [s.start[1], s.end[1]]
                else:
                    xs, ys = arc_points(s)
                style = "--" if s.layer == "AXIS" else "-"
                self.ax.plot(xs, ys, style, color=COLORS[s.layer], lw=1.5)
        self.derived.setText(f"L_shaft = {p.L_shaft:.2f} mm   "
                             f"R_tip = {p.R_tip:.2f} mm")
        self.ax.set_aspect("equal")
        self.ax.set_xlabel("radius x [mm]")
        self.ax.set_ylabel("axial y [mm]")
        self.ax.grid(True, alpha=0.3)
        self.canvas.draw_idle()

    def export(self):
        p = self.current_params()
        path, _ = QFileDialog.getSaveFileName(self, "Save DXF",
                                              "pintle_injector.dxf",
                                              "DXF files (*.dxf)")
        if not path:
            return 
        try:
            generate_pintle_dxf(p, not self.full_box.isChecked(), path)
            QMessageBox.information(self, "Exported", f"Saved {path}")
        except Exception as e:
            QMessageBox.warning(self, "Export failed", str(e))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())