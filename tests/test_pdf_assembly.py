from __future__ import annotations

from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import thisplot as tp


class TestPdfAssembly(unittest.TestCase):
    def test_measure_aspect_and_layout_equal_height_row(self) -> None:
        fake_infos = {
            "a.pdf": "Title: a\nPage size:      200 x 100 pts\n",
            "b.pdf": "Title: b\nPage size:      100 x 100 pts\n",
        }

        def fake_run(cmd, **kwargs):
            name = Path(cmd[1]).name
            return mock.Mock(stdout=fake_infos[name], returncode=0)

        with (
            mock.patch(
                "thisplot.pdf_assembly._find_tool", return_value="/usr/bin/pdfinfo"
            ),
            mock.patch("thisplot.pdf_assembly.subprocess.run", side_effect=fake_run),
        ):
            self.assertAlmostEqual(tp.measure_aspect(Path("/tmp/a.pdf")), 0.5)
            h_row, coords = tp.layout_equal_height_row(
                [Path("/tmp/a.pdf"), Path("/tmp/b.pdf")],
                x_left=10.0,
                x_right=100.0,
                gap_col=6.0,
            )
            # usable width = 84; inv_sum = 2 + 1 = 3 -> h_row = 28; widths = 56, 28
            self.assertAlmostEqual(h_row, 28.0)
            self.assertAlmostEqual(coords[0][0], 10.0)
            self.assertAlmostEqual(coords[0][1], 56.0)
            self.assertAlmostEqual(coords[1][0], 72.0)
            self.assertAlmostEqual(coords[1][1], 28.0)

    def test_assemble_pdf_figure_end_to_end_if_tex_available(self) -> None:
        if not (shutil.which("pdfcrop") and shutil.which("xelatex")):
            self.skipTest("pdfcrop or xelatex not available")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            p1 = root / "p1.pdf"
            p2 = root / "p2.pdf"
            for idx, p in enumerate((p1, p2)):
                fig, ax = plt.subplots(figsize=(2.2, 1.6))
                ax.plot([0, 1], [idx, 1 - idx])
                fig.savefig(p)
                plt.close(fig)
                tp.crop_pdf_tight(p)

            h_row, coords = tp.layout_equal_height_row(
                [p1, p2], x_left=6.0, x_right=160.0
            )
            panels = [
                tp.PdfPanel("A", coords[0][0], h_row + 6.0, coords[0][1], p1),
                tp.PdfPanel("B", coords[1][0], h_row + 6.0, coords[1][1], p2),
            ]
            out_pdf = tp.assemble_pdf_figure(
                "composite",
                (170.0, h_row + 12.0),
                panels,
                root / "out",
                png_dpi=150 if shutil.which("pdftoppm") else None,
            )
            self.assertTrue(out_pdf.exists())
            self.assertGreater(out_pdf.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
