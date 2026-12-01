import sys, numpy as np, ezdxf
from ezdxf import units
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QSlider
from PySide6.QtCore import Qt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

# --- DXF test ---
doc = ezdxf.new("R2010", setup=True)
doc.units = units.MM
doc.modelspace().add_line((0, 0), (10, 0))
doc.saveas("smoke.dxf")
print("ezdxf", ezdxf.__version__, "-> smoke.dxf written")

# --- GUI test ---
app = QApplication(sys.argv)
w = QWidget(); lay = QVBoxLayout(w)
fig = Figure(); canvas = FigureCanvasQTAgg(fig); ax = fig.add_subplot()
slider = QSlider(Qt.Orientation.Horizontal); slider.setRange(1, 10)
def redraw(k):
    x = np.linspace(0, 2 * np.pi, 200)
    ax.clear(); ax.plot(x, np.sin(k * x)); canvas.draw_idle()
slider.valueChanged.connect(redraw); redraw(1)
lay.addWidget(canvas); lay.addWidget(slider)
w.resize(600, 450); w.show()
sys.exit(app.exec())