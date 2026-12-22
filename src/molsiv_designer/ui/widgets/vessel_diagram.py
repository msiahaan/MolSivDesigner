"""Theme-adaptive (Light & Dark Mode) and Interactive CAD/PFD 2D schematic canvas for the adsorber vessel."""

from __future__ import annotations

from typing import List, Optional, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import QToolTip, QWidget

from molsiv_designer.data.custom_components import format_sieve_label, get_sieve_by_id
from molsiv_designer.models.project import ProjectData
from molsiv_designer.models.results import FullEvaluationResult
from molsiv_designer.ui.theme import get_palette
from molsiv_designer.uom.converter import BAR_TO_PSI, KG_TO_LB, M_TO_FT, MM_TO_FT, MM_TO_IN, c_to_unit


class VesselDiagramWidget(QWidget):
    """Renders a modern SaaS/CAD 2D cross-sectional schematic with interactive hover highlights & tooltips."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(420, 360)
        self.setMouseTracking(True)
        self._project: Optional[ProjectData] = None
        self._result: Optional[FullEvaluationResult] = None
        self._theme_mode: str = "LIGHT"
        self._hovered_zone_id: Optional[str] = None
        self._interactive_zones: List[Tuple[str, QRectF, str]] = []

    def set_theme(self, mode: str) -> None:
        self._theme_mode = mode.upper()
        self.update()

    def set_data(self, project: ProjectData, result: FullEvaluationResult) -> None:
        self._project = project
        self._result = result
        self.update()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        pos = QPointF(event.position())
        found_id: Optional[str] = None
        found_tip: str = ""
        for zone_id, rect, tip in self._interactive_zones:
            if rect.contains(pos):
                found_id = zone_id
                found_tip = tip
                break

        if found_id != self._hovered_zone_id:
            self._hovered_zone_id = found_id
            self.setToolTip(found_tip)
            if found_tip:
                QToolTip.showText(event.globalPosition().toPoint(), found_tip, self)
            else:
                QToolTip.hideText()
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        if self._hovered_zone_id is not None:
            self._hovered_zone_id = None
            self.setToolTip("")
            self.update()
        super().leaveEvent(event)

    def _draw_dim_line(
        self,
        painter: QPainter,
        x: float,
        y1: float,
        y2: float,
        label: str,
        color: QColor,
        tick_w: float = 6.0,
        label_y_offset: float = 0.0,
    ) -> None:
        """Draw a vertical CAD dimension line with arrowheads and a theme-aware pill label."""
        p = get_palette(self._theme_mode)
        pen = QPen(color, 1.5)
        painter.setPen(pen)
        painter.drawLine(QPointF(x, y1), QPointF(x, y2))
        painter.drawLine(QPointF(x - tick_w, y1), QPointF(x + tick_w, y1))
        painter.drawLine(QPointF(x - tick_w, y2), QPointF(x + tick_w, y2))

        aw = 3.8
        ah = 5.8
        painter.drawLine(QPointF(x, y1), QPointF(x - aw, y1 + ah))
        painter.drawLine(QPointF(x, y1), QPointF(x + aw, y1 + ah))
        painter.drawLine(QPointF(x, y2), QPointF(x - aw, y2 - ah))
        painter.drawLine(QPointF(x, y2), QPointF(x + aw, y2 - ah))

        mid_y = 0.5 * (y1 + y2) + label_y_offset
        font = QFont("Segoe UI", 8, QFont.Weight.Bold)
        painter.setFont(font)
        fm = painter.fontMetrics()
        tw = fm.horizontalAdvance(label) + 14
        th = fm.height() + 6
        pill_x = min(x - tw * 0.5, x - 6.0)
        pill_rect = QRectF(pill_x, mid_y - th * 0.5, tw, th)
        painter.setPen(QPen(color, 1.2))
        painter.setBrush(QColor(p.bg_card))
        painter.drawRoundedRect(pill_rect, 6, 6)
        painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, label)

    def _draw_support_balls_pattern(self, painter: QPainter, rect: QRectF, hovered: bool = False) -> None:
        """Draw inert ceramic support ball layer with spherical bead pattern."""
        is_dark = self._theme_mode == "DARK"
        grad = QLinearGradient(rect.left(), rect.top(), rect.right(), rect.top())
        if is_dark:
            grad.setColorAt(0.0, QColor("#334155"))
            grad.setColorAt(0.5, QColor("#475569"))
            grad.setColorAt(1.0, QColor("#1e293b"))
        else:
            grad.setColorAt(0.0, QColor("#cbd5e1"))
            grad.setColorAt(0.5, QColor("#e2e8f0"))
            grad.setColorAt(1.0, QColor("#94a3b8"))
        painter.fillRect(rect, QBrush(grad))

        painter.setPen(QPen(QColor("#64748b"), 0.8))
        painter.setBrush(QColor("#94a3b8") if is_dark else QColor("#f8fafc"))
        r = 3.5
        step_x = 10.0
        step_y = 7.0
        y = rect.top() + 3.5
        row_idx = 0
        while y + r <= rect.bottom() - 1.0:
            x_offset = 5.0 if (row_idx % 2 == 0) else 10.0
            x = rect.left() + x_offset
            while x + r <= rect.right() - 3.0:
                painter.drawEllipse(QPointF(x, y), r, r)
                x += step_x
            y += step_y
            row_idx += 1

        border_col = QColor("#38bdf8") if hovered else QColor("#64748b")
        painter.setPen(QPen(border_col, 1.6 if hovered else 1.0, Qt.PenStyle.DashLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(rect)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._interactive_zones.clear()

        p = get_palette(self._theme_mode)
        is_dark = self._theme_mode == "DARK"
        rect = QRectF(self.rect())

        # 1. Blueprint Canvas Card Background & Engineering Grid
        painter.setPen(QPen(QColor(p.border_card), 1.2))
        painter.setBrush(QColor(p.canvas_bg))
        painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 14, 14)

        grid_pen = QPen(QColor(p.canvas_grid), 1.0)
        painter.setPen(grid_pen)
        grid_step = 24
        for gx in range(grid_step, int(rect.width()), grid_step):
            painter.drawLine(gx, 4, gx, int(rect.height()) - 4)
        for gy in range(grid_step, int(rect.height()), grid_step):
            painter.drawLine(4, gy, int(rect.width()) - 4, gy)

        if self._project is None or self._result is None:
            return

        sizing = self._result.sizing
        hyd = self._result.hydraulics
        thermo = self._result.thermo
        regen = self._result.regen
        sieve = get_sieve_by_id(self._project.sieve_id)
        sieve_label = format_sieve_label(self._project.sieve_id, self._project.mix_particle_sizes)
        is_mixed = bool(self._project.mix_particle_sizes)
        is_metric = self._project.unit_system == "METRIC"

        w = rect.width()
        h = rect.height()

        # 2. Canvas Header Strip
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(p.text_secondary))
        painter.drawText(
            QRectF(18, 12, w - 36, 22),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            f"2D VESSEL & BED ZONE BLUEPRINT   •   {self._project.total_beds} Adsorbers ({self._project.online_beds} Online / {self._project.total_beds - self._project.online_beds} Regen)   •   {sieve_label}",
        )

        # 3. Vessel Shell Coordinates (Responsive to canvas dimensions)
        vx = max(145.0, w * 0.22)
        vw = min(215.0, max(150.0, w * 0.25))
        vy = 74.0
        vh = max(210.0, h - 146.0)
        head_h = 26.0

        # Top & Bottom Flanged Nozzles
        nozzle_w = 18.0
        nozzle_x = vx + 0.5 * (vw - nozzle_w)
        painter.setPen(QPen(QColor("#94a3b8" if is_dark else "#334155"), 1.8))
        painter.setBrush(QColor("#334155" if is_dark else "#cbd5e1"))
        painter.drawRect(QRectF(nozzle_x, vy - head_h - 18, nozzle_w, 18))
        painter.drawRect(QRectF(nozzle_x - 6, vy - head_h - 22, nozzle_w + 12, 5))
        painter.drawRect(QRectF(nozzle_x, vy + vh + head_h, nozzle_w, 18))
        painter.drawRect(QRectF(nozzle_x - 6, vy + vh + head_h + 17, nozzle_w + 12, 5))

        # 3D Cylindrical Metallic Shell
        shell_grad = QLinearGradient(vx, vy, vx + vw, vy)
        if is_dark:
            shell_grad.setColorAt(0.0, QColor("#1e293b"))
            shell_grad.setColorAt(0.20, QColor("#334155"))
            shell_grad.setColorAt(0.50, QColor("#475569"))
            shell_grad.setColorAt(0.85, QColor("#334155"))
            shell_grad.setColorAt(1.0, QColor("#0f172a"))
        else:
            shell_grad.setColorAt(0.0, QColor("#cbd5e1"))
            shell_grad.setColorAt(0.20, QColor("#f8fafc"))
            shell_grad.setColorAt(0.50, QColor("#ffffff"))
            shell_grad.setColorAt(0.85, QColor("#e2e8f0"))
            shell_grad.setColorAt(1.0, QColor("#94a3b8"))

        path = QPainterPath()
        path.moveTo(vx, vy)
        path.arcTo(QRectF(vx, vy - head_h, vw, head_h * 2), 180, -180)
        path.lineTo(vx + vw, vy + vh)
        path.arcTo(QRectF(vx, vy + vh - head_h, vw, head_h * 2), 0, -180)
        path.closeSubpath()

        painter.setPen(QPen(QColor("#94a3b8" if is_dark else "#1e293b"), 2.4))
        painter.setBrush(QBrush(shell_grad))
        painter.drawPath(path)

        # Tangent lines
        painter.setPen(QPen(QColor("#64748b"), 1.0, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(vx, vy), QPointF(vx + vw, vy))
        painter.drawLine(QPointF(vx, vy + vh), QPointF(vx + vw, vy + vh))

        # 4. Internal Zones
        l_tt = max(0.5, sizing.tangent_to_tangent_m)
        top_free_frac = (0.5 * sizing.freeboard_height_m) / l_tt
        top_ball_frac = (0.5 * sizing.support_balls_height_m) / l_tt
        bot_ball_frac = (0.5 * sizing.support_balls_height_m) / l_tt

        inner_pad = 4.0
        ix = vx + inner_pad
        iw = vw - 2 * inner_pad

        h_top_free = max(16.0, min(30.0, top_free_frac * vh))
        h_top_ball = max(14.0, min(20.0, top_ball_frac * vh))
        h_bot_ball = max(14.0, min(20.0, bot_ball_frac * vh))
        h_bot_free = max(14.0, min(28.0, top_free_frac * vh))

        avail_bed_px = max(80.0, vh - (h_top_free + h_top_ball + h_bot_ball + h_bot_free))
        bed_total_m = max(0.05, sizing.total_bed_height_m)
        top_layer_m = sizing.layer_1_8_height_m if is_mixed else sizing.ez_height_m
        h_ez = max(40.0, avail_bed_px * (top_layer_m / bed_total_m))
        h_mtz = max(28.0, avail_bed_px - h_ez)
        if h_ez + h_mtz > avail_bed_px:
            scale = avail_bed_px / (h_ez + h_mtz)
            h_ez *= scale
            h_mtz *= scale

        y_cur = vy + h_top_free

        # Top Ceramic Balls
        r_top_ball = QRectF(ix, y_cur, iw, h_top_ball)
        self._draw_support_balls_pattern(painter, r_top_ball, self._hovered_zone_id == "TOP_BALLS")
        self._interactive_zones.append(
            ("TOP_BALLS", r_top_ball, "Top Inert Ceramic Support Layer (150 mm): Protects sieve bed from inlet jet momentum & liquid droplets.")
        )
        y_cur += h_top_ball
        y_bed_top = y_cur

        if is_mixed:
            # Top Layer: 1/8" Particles (Equilibrium Zone)
            r_ez = QRectF(ix, y_cur, iw, h_ez)
            ez_grad = QLinearGradient(r_ez.left(), r_ez.top(), r_ez.right(), r_ez.top())
            if is_dark:
                ez_grad.setColorAt(0.0, QColor("#1d4ed8"))
                ez_grad.setColorAt(0.5, QColor("#2563eb"))
                ez_grad.setColorAt(1.0, QColor("#1e40af"))
            else:
                ez_grad.setColorAt(0.0, QColor("#93c5fd"))
                ez_grad.setColorAt(0.5, QColor("#dbeafe"))
                ez_grad.setColorAt(1.0, QColor("#60a5fa"))
            painter.fillRect(r_ez, QBrush(ez_grad))
            ez_hovered = self._hovered_zone_id == "EZ"
            painter.setPen(QPen(QColor("#38bdf8" if ez_hovered else ("#60a5fa" if is_dark else "#1d4ed8")), 2.2 if ez_hovered else 1.3))
            painter.drawRect(r_ez)
            self._interactive_zones.append(
                (
                    "EZ",
                    r_ez,
                    f"1/8\" Particles Layer (Top): Height = {sizing.layer_1_8_height_m:.2f} m ({sizing.layer_1_8_height_m * M_TO_FT:.2f} ft) • "
                    f"Sieve Mass = {sizing.layer_1_8_mass_kg:,.0f} kg ({sizing.layer_1_8_mass_kg * KG_TO_LB:,.0f} lb) • "
                    f"Remainder of total bed mass above 2.5 × MTZ 1/16\" layer",
                )
            )
            y_cur += h_ez

            # Bottom Layer: 1/16" Particles (Mass Transfer Zone)
            r_mtz = QRectF(ix, y_cur, iw, h_mtz)
            mtz_grad = QLinearGradient(r_mtz.left(), r_mtz.top(), r_mtz.right(), r_mtz.top())
            if is_dark:
                mtz_grad.setColorAt(0.0, QColor("#b45309"))
                mtz_grad.setColorAt(0.5, QColor("#d97706"))
                mtz_grad.setColorAt(1.0, QColor("#92400e"))
            else:
                mtz_grad.setColorAt(0.0, QColor("#fcd34d"))
                mtz_grad.setColorAt(0.5, QColor("#fef3c7"))
                mtz_grad.setColorAt(1.0, QColor("#f59e0b"))
            painter.fillRect(r_mtz, QBrush(mtz_grad))
            mtz_hovered = self._hovered_zone_id == "MTZ"
            painter.setPen(QPen(QColor("#fde047" if mtz_hovered else ("#fbbf24" if is_dark else "#b45309")), 2.2 if mtz_hovered else 1.3))
            painter.drawRect(r_mtz)
            self._interactive_zones.append(
                (
                    "MTZ",
                    r_mtz,
                    f"1/16\" Particles Layer (Bottom, 2.5 × MTZ): Height = {sizing.layer_1_16_height_m:.2f} m ({sizing.layer_1_16_height_m * M_TO_FT:.2f} ft) • "
                    f"Sieve Mass = {sizing.layer_1_16_mass_kg:,.0f} kg ({sizing.layer_1_16_mass_kg * KG_TO_LB:,.0f} lb) • "
                    f"2.5 × {sizing.sieve_mass_mtz_kg:,.0f} kg MTZ",
                )
            )
            y_cur += h_mtz
        else:
            # Single Unified Sieve Bed (No Split)
            r_bed_zone = QRectF(ix, y_cur, iw, h_ez + h_mtz)
            bed_grad = QLinearGradient(r_bed_zone.left(), r_bed_zone.top(), r_bed_zone.right(), r_bed_zone.top())
            if is_dark:
                bed_grad.setColorAt(0.0, QColor("#1d4ed8"))
                bed_grad.setColorAt(0.5, QColor("#2563eb"))
                bed_grad.setColorAt(1.0, QColor("#1e40af"))
            else:
                bed_grad.setColorAt(0.0, QColor("#93c5fd"))
                bed_grad.setColorAt(0.5, QColor("#dbeafe"))
                bed_grad.setColorAt(1.0, QColor("#60a5fa"))
            painter.fillRect(r_bed_zone, QBrush(bed_grad))
            bed_hovered = self._hovered_zone_id == "BED"
            painter.setPen(QPen(QColor("#38bdf8" if bed_hovered else ("#60a5fa" if is_dark else "#1d4ed8")), 2.2 if bed_hovered else 1.3))
            painter.drawRect(r_bed_zone)
            self._interactive_zones.append(
                (
                    "BED",
                    r_bed_zone,
                    f"Active Sieve Bed ({sieve['nominal_size']} {sieve['shape']}): Height = {sizing.total_bed_height_m:.2f} m ({sizing.total_bed_height_m * M_TO_FT:.2f} ft) • "
                    f"Sieve Mass = {sizing.total_sieve_per_bed_kg:,.0f} kg ({sizing.total_sieve_per_bed_kg * KG_TO_LB:,.0f} lb) • "
                    f"EZ = {sizing.ez_height_m:.2f} m / MTZ = {sizing.mtz_height_m:.2f} m • "
                    f"Effective Capacity = {sizing.effective_capacity_wt_frac * 100:.2f} wt%",
                )
            )
            y_cur += h_ez + h_mtz
        y_bed_bot = y_cur

        # Bottom Ceramic Balls
        r_bot_ball = QRectF(ix, y_cur, iw, h_bot_ball)
        self._draw_support_balls_pattern(painter, r_bot_ball, self._hovered_zone_id == "BOT_BALLS")
        self._interactive_zones.append(
            ("BOT_BALLS", r_bot_ball, "Bottom Inert Ceramic Support Layer (150 mm): Supports sieve bed above outlet support grid.")
        )

        # 5. Format Units for Zone Labels & Floating Stream Cards
        shape_plural = "BEADS" if str(sieve["shape"]).lower() == "bead" else "PELLETS"
        if is_metric:
            d_txt = f"D_i = {self._project.vessel_id_mm:.0f} mm"
            l_tt_txt = f"L_T-T = {sizing.tangent_to_tangent_m:.2f} m"
            l_bed_txt = f"L_bed = {sizing.total_bed_height_m:.2f} m"
            ez_txt = f"1/8\" PARTICLES (TOP)\n{sizing.layer_1_8_height_m:.2f} m  •  {sizing.layer_1_8_mass_kg:,.0f} kg"
            mtz_txt = f"1/16\" PARTICLES (BOTTOM)\n{sizing.layer_1_16_height_m:.2f} m  •  {sizing.layer_1_16_mass_kg:,.0f} kg"
            bed_txt = f"{sieve['sieve_type']} {sieve['nominal_size']} {shape_plural}\n{sizing.total_bed_height_m:.2f} m  •  {sizing.total_sieve_per_bed_kg:,.0f} kg"
            feed_card_lines = [
                f"Pressure: {self._project.feed_pressure_barg:.1f} bar(g)   •   Temp: {self._project.feed_temperature_c:.1f} °C",
                f"Flowrate: {thermo.std_flow_sm3_h:,.0f} Sm³/h ({thermo.mass_flow_kg_h:,.0f} kg/h)",
                f"Inlet Moisture: {thermo.inlet_water_mg_sm3:.1f} mg/Sm³ ({thermo.inlet_water_ppmv:.0f} ppmv)",
            ]
            bed_card_lines = [
                f"Water Removed: {sizing.water_removed_kg_h:.1f} kg/h ({sizing.water_load_per_bed_kg:,.0f} kg/cycle)",
                f"Effective Capacity: {sizing.effective_capacity_wt_frac * 100:.2f} wt%  •  Wall: {regen.wall_thickness_mm:.1f} mm",
                f"Fouled End-of-Run ΔP: {hyd.fouled_bed_dp_bar:.3f} bar ({hyd.dp_per_m_kpa:.2f} kPa/m clean)",
            ]
            out_card_lines = [
                f"Product Spec: {thermo.product_water_ppmv:.3g} ppmv ({thermo.product_water_mg_sm3:.3g} mg/Sm³)",
                f"Regen Gas Flow: {regen.regen_std_flow_sm3_h:,.0f} Sm³/h @ {regen.regen_inlet_temp_c:.0f} °C",
                f"Heater Duty: {regen.heater_duty_kw:.1f} kW ({regen.regen_slipstream_pct:.1f}% slipstream)",
            ]
        else:
            d_ft = self._project.vessel_id_mm * MM_TO_FT
            d_in = self._project.vessel_id_mm * MM_TO_IN
            d_txt = f"D_i = {d_ft:.2f} ft ({d_in:.0f} in)"
            l_tt_txt = f"L_T-T = {sizing.tangent_to_tangent_m * M_TO_FT:.2f} ft"
            l_bed_txt = f"L_bed = {sizing.total_bed_height_m * M_TO_FT:.2f} ft"
            ez_txt = f"1/8\" PARTICLES (TOP)\n{sizing.layer_1_8_height_m * M_TO_FT:.2f} ft  •  {sizing.layer_1_8_mass_kg * KG_TO_LB:,.0f} lb"
            mtz_txt = f"1/16\" PARTICLES (BOTTOM)\n{sizing.layer_1_16_height_m * M_TO_FT:.2f} ft  •  {sizing.layer_1_16_mass_kg * KG_TO_LB:,.0f} lb"
            bed_txt = f"{sieve['sieve_type']} {sieve['nominal_size']} {shape_plural}\n{sizing.total_bed_height_m * M_TO_FT:.2f} ft  •  {sizing.total_sieve_per_bed_kg * KG_TO_LB:,.0f} lb"
            feed_card_lines = [
                f"Pressure: {self._project.feed_pressure_barg * BAR_TO_PSI:.0f} psig   •   Temp: {c_to_unit(self._project.feed_temperature_c, '°F'):.1f} °F",
                f"Flowrate: {thermo.field_flow_mmscfd:.2f} MMSCFD ({thermo.mass_flow_kg_h * KG_TO_LB:,.0f} lb/hr)",
                f"Inlet Moisture: {thermo.inlet_water_lb_mmscf:.2f} lb/MMscf ({thermo.inlet_water_ppmv:.0f} ppmv)",
            ]
            bed_card_lines = [
                f"Water Removed: {sizing.water_removed_lb_h:.1f} lb/hr ({sizing.water_load_per_bed_lb:,.0f} lb/cycle)",
                f"Effective Capacity: {sizing.effective_capacity_wt_frac * 100:.2f} wt%  •  Wall: {regen.wall_thickness_mm * MM_TO_IN:.2f} in",
                f"Fouled End-of-Run ΔP: {hyd.fouled_bed_dp_bar * BAR_TO_PSI:.2f} psi ({hyd.dp_per_ft_psi:.3f} psi/ft clean)",
            ]
            out_card_lines = [
                f"Product Spec: {thermo.product_water_ppmv:.3g} ppmv ({thermo.product_water_lb_mmscf:.4g} lb/MMscf)",
                f"Regen Gas Flow: {regen.regen_field_flow_mmscfd:.2f} MMSCFD @ {c_to_unit(regen.regen_inlet_temp_c, '°F'):.0f} °F",
                f"Heater Duty: {regen.heater_duty_mmbtu_hr:.2f} MMBtu/hr ({regen.regen_slipstream_pct:.1f}% slip)",
            ]

        # Zone labels
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        if is_mixed:
            painter.setPen(QColor("#ffffff" if is_dark else "#1e3a8a"))
            painter.drawText(r_ez, Qt.AlignmentFlag.AlignCenter, ez_txt)

            painter.setPen(QColor("#ffffff" if is_dark else "#78350f"))
            painter.drawText(r_mtz, Qt.AlignmentFlag.AlignCenter, mtz_txt)
        else:
            painter.setPen(QColor("#ffffff" if is_dark else "#1e3a8a"))
            painter.drawText(r_bed_zone, Qt.AlignmentFlag.AlignCenter, bed_txt)

        # Internal Diameter Pill across Top Freeboard
        d_pill = QRectF(vx + 16, vy + 2, vw - 32, 18)
        painter.setPen(QPen(QColor(p.border_input), 1.0))
        painter.setBrush(QColor(p.bg_card))
        painter.drawRoundedRect(d_pill, 5, 5)
        painter.setPen(QColor(p.text_primary))
        painter.drawText(d_pill, Qt.AlignmentFlag.AlignCenter, d_txt)

        # 6. Staggered Left-Side CAD Vertical Dimension Lines (L_T-T and L_bed)
        self._draw_dim_line(
            painter,
            vx - 96.0,
            vy,
            vy + vh,
            l_tt_txt,
            QColor("#94a3b8" if is_dark else "#334155"),
            label_y_offset=-38.0,
        )
        self._draw_dim_line(
            painter,
            vx - 26.0,
            y_bed_top,
            y_bed_bot,
            l_bed_txt,
            QColor("#38bdf8" if is_dark else "#2563eb"),
            label_y_offset=38.0,
        )

        # 7. Responsive Right-Side Web Callout Cards
        card_x = vx + vw + 22.0
        card_w = max(185.0, w - card_x - 18.0)
        card_h = min(76.0, max(64.0, (vh - 16.0) / 3.3))
        if card_w >= 140.0:
            r_feed = QRectF(card_x, vy - 10, card_w, card_h)
            r_bed = QRectF(card_x, vy + 0.5 * (vh - card_h), card_w, card_h)
            r_out = QRectF(card_x, vy + vh - card_h + 10, card_w, card_h)

            self._draw_callout_card(
                painter,
                r_feed,
                "▼ WET FEED GAS INLET (TOP)",
                feed_card_lines,
                QColor("#38bdf8" if is_dark else "#0284c7"),
                QColor("#111827" if is_dark else "#ffffff"),
                QColor(p.text_primary),
            )
            self._draw_callout_card(
                painter,
                r_bed,
                f"◆ ADSORPTION BED & WALL (L/D = {sizing.ld_ratio:.2f})",
                bed_card_lines,
                QColor("#818cf8" if is_dark else "#4f46e5"),
                QColor("#111827" if is_dark else "#ffffff"),
                QColor(p.text_primary),
            )
            self._draw_callout_card(
                painter,
                r_out,
                "▼ DRY PRODUCT OUTLET / ▲ HOT REGEN INLET",
                out_card_lines,
                QColor("#34d399" if is_dark else "#059669"),
                QColor("#111827" if is_dark else "#ffffff"),
                QColor(p.text_primary),
            )

    @staticmethod
    def _draw_callout_card(
        painter: QPainter,
        rect: QRectF,
        header: str,
        lines: list[str],
        accent: QColor,
        bg: QColor,
        text_color: QColor,
    ) -> None:
        painter.setPen(QPen(accent, 1.3))
        painter.setBrush(bg)
        painter.drawRoundedRect(rect, 10, 10)

        bar_rect = QRectF(rect.left() + 3, rect.top() + 6, 4, rect.height() - 12)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent)
        painter.drawRoundedRect(bar_rect, 2, 2)

        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(accent)
        painter.drawText(
            rect.adjusted(14, 5, -8, -4),
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft,
            header,
        )

        painter.setFont(QFont("Segoe UI", 8.1))
        painter.setPen(text_color)
        line_step = max(13.5, (rect.height() - 24.0) / max(1, len(lines)))
        y_off = 22.0
        for line in lines:
            painter.drawText(
                rect.adjusted(14, y_off, -8, -2),
                Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft,
                line,
            )
            y_off += line_step
