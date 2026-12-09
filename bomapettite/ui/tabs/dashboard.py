"""Dashboard con KPIs y gráficos (Qt Charts)."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

from PySide6.QtCharts import (
    QBarCategoryAxis, QBarSeries, QBarSet, QChart, QChartView,
    QPieSeries, QValueAxis,
)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)

from bomapettite.config import Settings
from bomapettite.core import reports
from bomapettite.ui import icons

log = logging.getLogger(__name__)


class DashboardTab(QWidget):
    mensaje = Signal(str)

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self.settings = settings
        self._build_ui()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._actualizar)
        self._timer.start(15_000)
        self._actualizar()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 16, 16, 16)
        outer.setSpacing(12)

        header = QHBoxLayout()
        titulo = QLabel("Dashboard")
        titulo.setObjectName("section-title")
        header.addWidget(titulo)
        header.addStretch(1)
        header.addWidget(QLabel("Período:"))
        self._periodo = QComboBox()
        self._periodo.addItems(["Hoy", "Últimos 7 días", "Últimos 30 días"])
        self._periodo.setCurrentIndex(0)
        self._periodo.currentIndexChanged.connect(self._actualizar)
        header.addWidget(self._periodo)
        btn_refresh = QPushButton()
        btn_refresh.setIcon(icons.icon("refresh", "#37a9e4"))
        btn_refresh.setToolTip("Refrescar")
        btn_refresh.clicked.connect(self._actualizar)
        header.addWidget(btn_refresh)
        outer.addLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        cont = QWidget()
        col = QVBoxLayout(cont)
        col.setSpacing(16)

        kpis = QHBoxLayout()
        kpis.setSpacing(12)
        self._kpi_ingresos = self._kpi_card(
            "money", "Ingresos", "$0.00", "#37a9e4"
        )
        self._kpi_pedidos = self._kpi_card(
            "orders", "Pedidos", "0", "#7fae87"
        )
        self._kpi_promedio = self._kpi_card(
            "dashboard", "Ticket promedio", "$0.00", "#37a9e4"
        )
        self._kpi_top = self._kpi_card(
            "trophy", "Producto estrella", "—", "#d4a574"
        )
        for k in (self._kpi_ingresos, self._kpi_pedidos,
                  self._kpi_promedio, self._kpi_top):
            kpis.addWidget(k)
        col.addLayout(kpis)

        charts_row = QHBoxLayout()
        charts_row.setSpacing(12)

        self._chart_horas = self._crear_chart_horas()
        charts_row.addWidget(self._chart_horas, 3)

        self._chart_categorias = self._crear_chart_categorias()
        charts_row.addWidget(self._chart_categorias, 2)

        col.addLayout(charts_row)
        col.addStretch(1)

        scroll.setWidget(cont)
        outer.addWidget(scroll, 1)

    def _kpi_card(self, icon_name: str, titulo: str, valor: str, color: str) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        card.setMinimumHeight(120)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(6)

        top = QHBoxLayout()
        ic = QLabel()
        ic.setPixmap(icons.pixmap(icon_name, color, 20))
        ic.setFixedSize(20, 20)
        tt = QLabel(titulo)
        tt.setStyleSheet(
            "color: #7b8a9d; font-size: 11px; font-weight: 700; "
            "letter-spacing: .08em; text-transform: uppercase;"
        )
        top.addWidget(ic)
        top.addWidget(tt)
        top.addStretch(1)
        lay.addLayout(top)

        val = QLabel(valor)
        val.setStyleSheet(
            f"color: {color}; font-size: 26px; font-weight: 700; "
            "letter-spacing: -.02em;"
        )
        lay.addWidget(val)

        card._val = val
        return card

    def _crear_chart_horas(self) -> QChartView:
        chart = QChart()
        chart.setTitle("Ventas por hora")
        chart.setTitleBrush(QColor("#ece7df"))
        chart.setBackgroundBrush(QColor("#14141a"))
        chart.setBackgroundRoundness(8)
        chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)
        chart.legend().setVisible(False)

        self._series_horas = QBarSeries()
        self._bar_set = QBarSet("Ventas")
        self._bar_set.setColor(QColor("#1793d1"))
        self._bar_set.setBorderColor(QColor("#1793d1"))
        self._series_horas.append(self._bar_set)
        chart.addSeries(self._series_horas)

        self._axis_horas = QBarCategoryAxis()
        self._axis_horas.setLabelsColor(QColor("#7b8a9d"))
        horas = [f"{h:02d}" for h in range(0, 24, 2)]
        self._axis_horas.append(horas)
        chart.addAxis(self._axis_horas, Qt.AlignmentFlag.AlignBottom)
        self._series_horas.attachAxis(self._axis_horas)

        self._axis_valor_h = QValueAxis()
        self._axis_valor_h.setLabelsColor(QColor("#7b8a9d"))
        self._axis_valor_h.setLabelFormat("%.0f")
        chart.addAxis(self._axis_valor_h, Qt.AlignmentFlag.AlignLeft)
        self._series_horas.attachAxis(self._axis_valor_h)

        view = QChartView(chart)
        view.setRenderHint(QPainter.RenderHint.Antialiasing)
        view.setMinimumHeight(280)
        return view

    def _crear_chart_categorias(self) -> QChartView:
        chart = QChart()
        chart.setTitle("Ventas por categoría")
        chart.setTitleBrush(QColor("#ece7df"))
        chart.setBackgroundBrush(QColor("#14141a"))
        chart.setBackgroundRoundness(8)
        chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)
        chart.legend().setVisible(True)
        chart.legend().setLabelColor(QColor("#c9c4bc"))

        self._series_cat = QPieSeries()
        self._series_cat.setHoleSize(0.4)
        chart.addSeries(self._series_cat)

        view = QChartView(chart)
        view.setRenderHint(QPainter.RenderHint.Antialiasing)
        view.setMinimumHeight(280)
        return view

    def _periodo_rango(self):
        idx = self._periodo.currentIndex()
        hoy = datetime.now().date()
        if idx == 0:
            return hoy, hoy
        if idx == 1:
            return hoy - timedelta(days=6), hoy
        return hoy - timedelta(days=29), hoy

    def _actualizar(self) -> None:
        try:
            periodo = self._periodo_rango()

            kpis = reports.kpis_dashboard(periodo)
            moneda = self.settings.moneda
            self._kpi_ingresos._val.setText(f"{moneda}{kpis['ingresos']:.2f}")
            self._kpi_pedidos._val.setText(str(kpis["pedidos"]))
            self._kpi_promedio._val.setText(f"{moneda}{kpis['ticket_promedio']:.2f}")
            top_text = (
                kpis["top_producto"][:18]
                if kpis["top_producto"] != "—" else "—"
            )
            self._kpi_top._val.setText(top_text)

            por_hora = reports.ventas_por_hora(periodo)
            self._bar_set.remove(0, self._bar_set.count())
            buckets = []
            for start in range(0, 24, 2):
                buckets.append(
                    round(por_hora.get(start, 0) + por_hora.get(start + 1, 0), 2)
                )
            for v in buckets:
                self._bar_set.append(v)
            max_v = max(buckets) if buckets else 0
            self._axis_valor_h.setRange(0, max(10, max_v * 1.15))

            por_cat = reports.ventas_por_categoria(periodo)
            self._series_cat.clear()
            paleta = [
                "#1793d1", "#37a9e4", "#7fae87", "#d4a574", "#b8613e",
                "#7a1c2f", "#9a7fb0", "#c9a961",
            ]
            for i, (cat, total) in enumerate(
                sorted(por_cat.items(), key=lambda x: -x[1])[:8]
            ):
                sl = self._series_cat.append(cat, max(total, 0.01))
                sl.setBrush(QColor(paleta[i % len(paleta)]))
                sl.setLabelColor(QColor("#c9c4bc"))

        except Exception as exc:
            log.exception("Error actualizando dashboard: %s", exc)
            self.mensaje.emit(f"Dashboard: {exc}")

    def actualizar_settings(self, settings: Settings) -> None:
        self.settings = settings
        self._actualizar()
