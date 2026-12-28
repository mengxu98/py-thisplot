from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import thisplot as tp


_PDFFONTS_ARIAL = (
    "name                                 type              encoding         emb sub uni object ID\n"
    "------------------------------------ ----------------- ---------------- --- --- --- ---------\n"
    "ABCDEF+ArialMT                       TrueType          WinAnsi          yes yes yes      8  0\n"
    "GHIJKL+STIXGeneral                   TrueType          WinAnsi          yes yes yes     12  0\n"
)

_PDFFONTS_FALLBACK = (
    "name                                 type              encoding         emb sub uni object ID\n"
    "------------------------------------ ----------------- ---------------- --- --- --- ---------\n"
    "ABCDEF+DejaVuSans                    TrueType          WinAnsi          yes yes yes      8  0\n"
)


class TestThisplot(unittest.TestCase):
    def setUp(self) -> None:
        tp.configure_style()

    def test_chinese_colors_and_palettes(self) -> None:
        cc = tp.ChineseColors()
        self.assertEqual(len(cc.colors), 1058)
        self.assertGreater(len(cc.blue), 50)
        pals = tp.chinese_palettes()
        self.assertIn("Chinese", pals)
        self.assertIn("ChineseContinuous", pals)
        self.assertIn("ChineseSet16", pals)
        self.assertIn("ChineseBlue", pals)
        self.assertEqual(len(pals["Chinese"]), 8)

        disc = tp.palette_colors(["a", "b", "c"], palette="Chinese")
        self.assertEqual(list(disc.keys()), ["a", "b", "c"])
        self.assertEqual(disc["a"], pals["Chinese"][0])

        cont = tp.palette_colors([1, 2, 3, 4], palette="Chinese", matched=True)
        self.assertEqual(len(cont), 4)

        with self.assertRaises(ValueError):
            tp.palette_colors(["a", "b"], palette="Paired")

        names = tp.show_palettes(palette_names=["Chinese", "ChineseRed"], plot=False)
        self.assertEqual(names, ["Chinese", "ChineseRed"])

    def test_colors_and_get_visual_colors(self) -> None:
        self.assertEqual(tp.col2hex("red"), "#FF0000")
        self.assertEqual(tp.adjust_colors("#000000", 0.5), "#808080")
        self.assertEqual(
            tp.blend_colors(["#FF0000", "#0000FF"], mode="average"), "#9F409F"
        )
        self.assertEqual(
            tp.blend_colors(["#FF0000", "#00FF00"], mode="screen"), "#FFFF40"
        )
        self.assertEqual(
            tp.blend_colors(["#FF0000", "#00FF00"], mode="multiply"), "#404040"
        )
        self.assertEqual(
            tp.blend_colors(["#FF0000", "#0000FF"], mode="blend"), "#AA0055"
        )
        rnd = tp.simple_colors(5, palette="Chinese", seed=7)
        self.assertEqual(len(rnd), 5)

        by_num = tp.get_colors(1)
        self.assertTrue(any(r["name"] == "shuilan" for r in by_num))
        by_ch = tp.get_colors("水蓝")
        self.assertEqual(by_ch[0]["hex"], "#D2F0F4")
        by_pal = tp.get_colors("Chinese")
        self.assertEqual(len(by_pal), 8)

        widget = tp.visual_colors(
            ["#1772B4", "#ED5736"], names=["群青", "妃色"], title="Demo"
        )
        self.assertIn("#1772B4", widget._repr_html_())
        self.assertIn("群<br>青", widget._repr_html_())

    def test_contrast_text_wcag_and_halo(self) -> None:
        self.assertEqual(tp.contrast_text("#162739"), "white")
        self.assertEqual(tp.contrast_text("#f5f8fb"), tp.SLATE["ink"])
        self.assertEqual(tp.contrast_text("black", alpha=0.15), tp.SLATE["ink"])
        self.assertEqual(
            tp.contrast_text(["navy", "ivory"]), ["white", tp.SLATE["ink"]]
        )

        fig, ax = plt.subplots(figsize=(3.0, 2.5))
        t1 = tp.halo_text(ax, 0.5, 0.5, "72%", facecolor="#1772B4")
        t2 = tp.halo_text(ax, 0.5, 0.3, "45%", facecolor="#F9BD10")
        self.assertEqual(t1.get_color(), "white")
        self.assertEqual(t2.get_color(), tp.SLATE["ink"])
        plt.close(fig)

    def test_themes_and_major_grid(self) -> None:
        fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(7.0, 2.5))
        ax1.scatter([1.2, 4.7, 8.3], [11.0, 27.5, 43.2])
        tp.theme_capped(ax1, x_cont=True, y_cont=True, enclose="both", grid="both")
        xb = ax1.spines["bottom"].get_bounds()
        yb = ax1.spines["left"].get_bounds()
        self.assertLessEqual(xb[0], 1.2)
        self.assertGreaterEqual(xb[1], 8.3)
        self.assertLessEqual(yb[0], 11.0)
        self.assertGreaterEqual(yb[1], 43.2)

        ax2.plot([0, 1, 2], [0, 2, 1], label="line")
        ax2.legend()
        tp.theme_this(ax2)
        tp.major_grid(ax2, grid_major=True)
        tp.no_legend(ax2)
        tp.no_x_text(ax2)
        tp.no_y_text(ax2)
        self.assertIsNone(ax2.get_legend())
        self.assertTrue(ax2.spines["top"].get_visible())

        ax3.scatter([0, 1], [0, 1])
        tp.theme_blank(ax3, xlab="UMAP 1", ylab="UMAP 2")
        for sp in ax3.spines.values():
            self.assertFalse(sp.get_visible())
        arrows = [p for p in ax3.patches if p.__class__.__name__ == "FancyArrowPatch"]
        self.assertEqual(len(arrows), 2)
        for arr in arrows:
            self.assertEqual(arr.shrinkA, 0.0)
            self.assertEqual(arr.shrinkB, 0.0)
        tp.no_margin(ax3)
        plt.close(fig)

    def test_cap_figure_axes_variants(self) -> None:
        fig, (ax_num, ax_cat, ax_barh) = plt.subplots(1, 3, figsize=(8.0, 2.5))
        ax_num.plot([0, 2, 4], [1, 5, 3])
        ax_num.set_ylabel("Left", color="#1772B4")
        ax_num.spines["left"].set_color("#1772B4")
        ax_twin = ax_num.twinx()
        ax_twin.plot([0, 2, 4], [10, 30, 20])
        ax_twin.spines["top"].set_visible(False)

        ax_cat.scatter([0, 1], [0, 1])
        ax_cat.set_xticks([0, 1])
        ax_cat.set_xticklabels(["A", "B"])
        ax_cat.set_yticks([0, 1])
        ax_cat.set_yticklabels(["X", "Y"])

        ax_barh.barh(["M1", "M2"], [0.4, 0.8])

        tp.cap_figure_axes(
            fig,
            axis_color="#354961",
            hide_discrete_y=True,
            hide_both_discrete=True,
            axis_linewidth=0.55,
            tick_length=2.2,
        )
        self.assertIsNotNone(ax_num.spines["bottom"].get_bounds())
        self.assertIsNotNone(ax_twin.spines["right"].get_bounds())
        self.assertFalse(ax_cat.spines["bottom"].get_visible())
        self.assertFalse(ax_cat.spines["left"].get_visible())
        self.assertFalse(ax_barh.spines["left"].get_visible())
        self.assertTrue(ax_barh.spines["bottom"].get_visible())
        plt.close(fig)

    def test_default_enclose_matches_r_thisplot(self) -> None:
        # theme_capped() encloses unconfigured linear axes by default and respects manual limits
        fig, (ax_auto, ax_man, ax_cap) = plt.subplots(1, 3, figsize=(8.0, 2.5))
        ax_auto.plot([0.08, 2.21], [0.11, 0.50])
        tp.theme_capped(ax_auto)
        xb = ax_auto.spines["bottom"].get_bounds()
        yb = ax_auto.spines["left"].get_bounds()
        self.assertLessEqual(xb[0], 0.08)
        self.assertGreaterEqual(xb[1], 2.21)
        self.assertLessEqual(yb[0], 0.11)
        self.assertGreaterEqual(yb[1], 0.50)

        ax_man.plot([0.08, 2.21], [0.11, 0.50])
        ax_man.set_ylim(0.15, 0.45)
        ax_man.set_yticks([0.15, 0.30, 0.45])
        tp.theme_capped(ax_man)
        # x was unconfigured -> enclosed; y was manual -> preserved
        self.assertGreaterEqual(ax_man.spines["bottom"].get_bounds()[1], 2.21)
        self.assertEqual(ax_man.spines["left"].get_bounds(), (0.15, 0.45))

        ax_cap.plot([0.08, 2.21], [0.11, 0.50])
        tp.cap_figure_axes(fig)
        self.assertLessEqual(ax_cap.spines["bottom"].get_bounds()[0], 0.08)
        self.assertGreaterEqual(ax_cap.spines["bottom"].get_bounds()[1], 2.21)
        self.assertLessEqual(ax_cap.spines["left"].get_bounds()[0], 0.11)
        self.assertGreaterEqual(ax_cap.spines["left"].get_bounds()[1], 0.50)
        plt.close(fig)

    def test_theme_blank_square_arrows_and_bar_zero_baseline(self) -> None:
        fig = plt.figure(figsize=(6.0, 2.0))
        ax = fig.add_axes([0.1, 0.1, 0.8, 0.8])
        ax.scatter([0, 1], [0, 1])
        tp.theme_blank(ax, xlen_npc=0.2, ylen_npc=0.2)
        arrows = [p for p in ax.patches if p.__class__.__name__ == "FancyArrowPatch"]
        self.assertEqual(len(arrows), 2)
        pos = ax.get_position()
        fw, fh = fig.get_size_inches()
        pw, ph = pos.width * fw, pos.height * fh
        x_end = arrows[0]._posA_posB[1]
        y_end = arrows[1]._posA_posB[1]
        phys_dx = (x_end[0] - 0.02) * pw
        phys_dy = (y_end[1] - 0.02) * ph
        self.assertAlmostEqual(phys_dx, phys_dy, places=5)
        plt.close(fig)

        fig2, ax2 = plt.subplots(figsize=(3.0, 2.5))
        ax2.bar(["A", "B"], [0.3, 0.65])
        tp.theme_capped(ax2, x_cont=False, y_cont=True, y_ticks=[0.0, 0.25, 0.50, 0.75])
        self.assertEqual(ax2.get_ylim()[0], 0.0)
        plt.close(fig2)

        # Manual xlim without FixedLocator ticks must still enclose plotted data span
        fig3, ax3 = plt.subplots(figsize=(3.0, 2.5))
        ax3.scatter([-0.14, 0.13], [-0.85, 0.92])
        ax3.set_xlim(-0.155, 0.155)
        ax3.set_ylim(-0.98, 1.05)
        tp.theme_capped(ax3, x_cont=True, y_cont=True)
        xb = ax3.spines["bottom"].get_bounds()
        yb = ax3.spines["left"].get_bounds()
        self.assertLessEqual(xb[0], -0.14)
        self.assertGreaterEqual(xb[1], 0.13)
        self.assertLessEqual(yb[0], -0.85)
        self.assertGreaterEqual(yb[1], 0.92)
        cb = tp.plot_colorbar(
            plt.cm.ScalarMappable(cmap="RdBu_r"),
            fig=fig3,
            ax=ax3,
            ticks=[0, 0.5, 1],
            label="Score",
        )
        self.assertEqual(cb.orientation, "vertical")
        self.assertGreater(cb.ax.get_position().x0, ax3.get_position().x1)
        self.assertAlmostEqual(cb.outline.get_linewidth(), 0.45, places=2)
        self.assertAlmostEqual(
            cb.ax.get_position().width * fig3.get_size_inches()[0] * 25.4,
            4.0,
            places=2,
        )
        self.assertAlmostEqual(
            cb.ax.get_position().height * fig3.get_size_inches()[1] * 25.4,
            20.0,
            places=2,
        )
        cb_h = tp.plot_colorbar(
            plt.cm.ScalarMappable(cmap="RdBu_r"),
            fig=fig3,
            ax=ax3,
            horizontal=True,
        )
        self.assertEqual(cb_h.orientation, "horizontal")
        self.assertAlmostEqual(
            cb_h.ax.get_position().width * fig3.get_size_inches()[0] * 25.4,
            36.0,
            places=2,
        )
        self.assertAlmostEqual(
            cb_h.ax.get_position().height * fig3.get_size_inches()[1] * 25.4,
            4.0,
            places=2,
        )

        ax3.bar([0.0], [0.2], label="Group A")
        leg = tp.place_legend(ax3)
        self.assertEqual(leg._loc, 6)  # center left (anchored to right of axes)
        self.assertAlmostEqual(leg.handlelength, 0.70, places=2)
        plt.close(fig3)

    def _make_demo_fig(self):
        fig = tp.figure_preset("overview")
        ax = fig.add_subplot(111)
        ax.plot([0, 1, 2], [1, 3, 2], color=tp.palette_colors(1, palette="Chinese")[0])
        ax.set_xlabel("X value")
        ax.set_ylabel("Y value")
        tp.theme_capped(ax, grid="y", enclose="both")
        tp.style_patchwork(fig, tag_levels="a")
        return fig

    def test_ordinary_export_and_invert(self) -> None:
        fig = self._make_demo_fig()
        extracted = tp.get_colors(fig)
        self.assertTrue(any(r["color"] == "#1772B4" for r in extracted))

        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "demo_fig"
            res = tp.save_figure(fig, out, formats=("pdf", "png", "svg"))
            self.assertTrue(out.with_suffix(".pdf").is_file())
            self.assertTrue(out.with_suffix(".png").is_file())
            self.assertTrue(out.with_suffix(".svg").is_file())
            self.assertIsNone(res["font_audit"])

            dark_png = tp.invert_png(out.with_suffix(".png"), quiet=True)
            self.assertTrue(dark_png.is_file())
            dark_svg = tp.invert_svg(out.with_suffix(".svg"), quiet=True)
            self.assertTrue(Path(dark_svg).is_file())

            mapped = tp.invert_svg(
                out.with_suffix(".svg"),
                color_map={"#ffffff": "#212529"},
                return_string=True,
                quiet=True,
            )
            self.assertIn("#212529", mapped)

            batch = tp.invert_figures(
                Path(td), output_dir=Path(td) / "dark_batch", quiet=True
            )
            self.assertEqual(len(batch), 2)

    def test_font_audit_unchecked_when_pdffonts_missing(self) -> None:
        with mock.patch("thisplot.themes.shutil.which", return_value=None):
            audit = tp.verify_pdf_fonts("dummy.pdf")
            self.assertEqual(audit["status"], "unchecked")
            self.assertFalse(audit["ok"])
            self.assertTrue(audit["skipped"])

            fig = self._make_demo_fig()
            with tempfile.TemporaryDirectory() as td:
                with self.assertRaisesRegex(RuntimeError, "unchecked"):
                    tp.save_figure(
                        fig,
                        Path(td) / "unchecked_fig",
                        formats=("pdf",),
                        check_fonts=True,
                    )

    def test_font_audit_failed_on_non_arial_fallback(self) -> None:
        fake_proc = subprocess.CompletedProcess(
            ["pdffonts", "dummy.pdf"], 0, stdout=_PDFFONTS_FALLBACK, stderr=""
        )
        with (
            mock.patch(
                "thisplot.themes.shutil.which", return_value="/usr/bin/pdffonts"
            ),
            mock.patch("thisplot.themes.subprocess.run", return_value=fake_proc),
        ):
            audit = tp.verify_pdf_fonts("dummy.pdf")
            self.assertEqual(audit["status"], "failed")
            self.assertFalse(audit["ok"])
            self.assertFalse(audit["skipped"])
            self.assertEqual(audit["non_arial"], ["ABCDEF+DejaVuSans"])

            fig = self._make_demo_fig()
            with tempfile.TemporaryDirectory() as td:
                with self.assertRaisesRegex(RuntimeError, "failed"):
                    tp.save_figure(
                        fig,
                        Path(td) / "fallback_fig",
                        formats=("pdf",),
                        check_fonts=True,
                    )

    def test_font_audit_passed_on_embedded_arial_mock(self) -> None:
        fake_proc = subprocess.CompletedProcess(
            ["pdffonts", "dummy.pdf"], 0, stdout=_PDFFONTS_ARIAL, stderr=""
        )
        with (
            mock.patch(
                "thisplot.themes.shutil.which", return_value="/usr/bin/pdffonts"
            ),
            mock.patch("thisplot.themes.subprocess.run", return_value=fake_proc),
        ):
            audit = tp.verify_pdf_fonts("dummy.pdf")
            self.assertEqual(audit["status"], "passed")
            self.assertTrue(audit["ok"])
            self.assertFalse(audit["skipped"])
            self.assertTrue(audit["has_arial"])
            self.assertEqual(audit["non_arial"], [])

    @unittest.skipUnless(
        bool(tp.register_arial()) and shutil.which("pdffonts") is not None,
        "Requires authentic Arial TrueType fonts and pdffonts",
    )
    def test_font_audit_real_embedded_arial_pdf(self) -> None:
        fig = self._make_demo_fig()
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "arial_fig"
            res = tp.save_figure(fig, out, formats=("pdf",), check_fonts=True)
            self.assertEqual(res["font_audit"]["status"], "passed")
            self.assertTrue(res["font_audit"]["ok"])
            self.assertTrue(res["font_audit"]["has_arial"])

    def test_utils(self) -> None:
        self.assertEqual(tp.to_percent(0.1234), "12.3%")
        z = tp.standardise(np.array([[1.0, 2.0, 3.0]]))
        self.assertAlmostEqual(float(np.mean(z)), 0.0)
        lo, hi = tp.clip_symmetric_range([-2.0, 0.5, 4.0], quantile=1.0)
        self.assertEqual((lo, hi), (-4.0, 4.0))
        p, wlo, whi = tp.wilson_ci(15, 20)
        self.assertAlmostEqual(p, 0.75)
        self.assertLess(wlo, p)
        self.assertGreater(whi, p)
        self.assertEqual(tp.p_stars(1e-4), "***")
        self.assertEqual(tp.fmt_p(0.0023), "0.0023")


if __name__ == "__main__":
    unittest.main()
