"""Modern SaaS Documentation Viewer Window for USER_GUIDE.md with Chapter Sidebar, Search & Math Formatting."""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import List, Optional, Tuple

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from molsiv_designer.ui.theme import apply_card_shadow, get_app_stylesheet, get_palette

PROJECT_ROOT = Path(__file__).resolve().parents[4]
USER_GUIDE_PATH = PROJECT_ROOT / "USER_GUIDE.md"


def _convert_latex_math_to_html(text: str) -> str:
    """Convert inline LaTeX math expressions ($...$) in USER_GUIDE.md into clean HTML typography."""

    def _replace_math(match: re.Match[str]) -> str:
        expr = match.group(1).strip()
        # Replace \text{...}
        expr = re.sub(r"\\text\{([^}]*)\}", r"\1", expr)
        # Replace common LaTeX symbols
        replacements = [
            (r"\\rightleftharpoons", "&#8652;"),
            (r"\\leftrightharpoons", "&#8652;"),
            (r"\\Delta\s*", "&Delta;"),
            (r"\\rho", "&rho;"),
            (r"\\mu", "&mu;"),
            (r"\\omega", "&omega;"),
            (r"\\times", "&times;"),
            (r"\\le", "&le;"),
            (r"\\ge", "&ge;"),
            (r"\\sim", "~"),
            (r"\\;", " "),
            (r"\\%", "%"),
        ]
        for pat, rep in replacements:
            expr = re.sub(pat, rep, expr)

        # Subscripts & superscripts: _{...}, _x, ^{...}, ^x
        expr = re.sub(r"_\{([^}]*)\}", r"<sub>\1</sub>", expr)
        expr = re.sub(r"_([A-Za-z0-9]+)", r"<sub>\1</sub>", expr)
        expr = re.sub(r"\^\{([^}]*)\}", r"<sup>\1</sup>", expr)
        expr = re.sub(r"\^([A-Za-z0-9\+]+)", r"<sup>\1</sup>", expr)
        return f"<span class='math'>{expr}</span>"

    return re.sub(r"\$([^$]+)\$", _replace_math, text)


def _format_inline_markdown(text: str, base_text_escaped: bool = True) -> str:
    """Convert inline markdown (code spans, links, bold, italics, LaTeX math, <br>) to HTML."""
    # Protect inline code spans first
    code_spans: List[str] = []

    def _save_code(m: re.Match[str]) -> str:
        idx = len(code_spans)
        code_spans.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"@@CODE_{idx}@@"

    s = re.sub(r"`([^`]+)`", _save_code, text)

    # Protect <br> tags
    s = s.replace("<br>", "@@BR@@").replace("<br/>", "@@BR@@")

    if base_text_escaped:
        s = html.escape(s, quote=False)

    # Restore <br>
    s = s.replace("@@BR@@", "<br>")

    # Convert inline LaTeX math ($...$)
    s = _convert_latex_math_to_html(s)

    # Markdown links [label](url) -> styled text or anchor
    s = re.sub(r"\[([^\]]+)\]\((#[^)]+)\)", r"<a href='\2'>\1</a>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"<span class='file-ref'>\1</span>", s)

    # Bold & Italic
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", s)

    # Restore code spans
    for idx, code_html in enumerate(code_spans):
        s = s.replace(f"@@CODE_{idx}@@", code_html)

    return s


def markdown_to_styled_html(md_text: str, theme_mode: str = "LIGHT") -> str:
    """Convert USER_GUIDE.md into a richly styled, theme-adaptive HTML document."""
    p = get_palette(theme_mode)
    is_dark = theme_mode.upper() == "DARK"

    code_bg = "#1e293b" if is_dark else "#f1f5f9"
    code_fg = "#38bdf8" if is_dark else "#0f172a"
    code_border = "#334155" if is_dark else "#cbd5e1"
    tbl_hdr_bg = "#1e293b" if is_dark else "#eef2ff"
    tbl_hdr_fg = "#e2e8f0" if is_dark else "#1e3a8a"
    tbl_alt_bg = "#161f30" if is_dark else "#f8fafc"
    quote_bg = "#1e1b4b" if is_dark else "#eff6ff"
    quote_border = "#6366f1" if is_dark else "#3b82f6"
    h2_border = "#334155" if is_dark else "#cbd5e1"
    link_color = "#818cf8" if is_dark else "#4f46e5"

    css = f"""
    <style>
      body {{
        font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
        font-size: 10pt;
        line-height: 1.55;
        color: {p.text_primary};
        background-color: {p.bg_card};
        margin: 14px 20px;
      }}
      h1 {{
        font-size: 17pt;
        font-weight: 800;
        color: {p.text_primary};
        margin-top: 4px;
        margin-bottom: 10px;
        padding-bottom: 8px;
        border-bottom: 2px solid {p.accent_primary};
      }}
      h2 {{
        font-size: 13.5pt;
        font-weight: 800;
        color: {link_color};
        margin-top: 22px;
        margin-bottom: 8px;
        padding-bottom: 5px;
        border-bottom: 1px solid {h2_border};
      }}
      h3 {{
        font-size: 11.2pt;
        font-weight: 700;
        color: {p.text_primary};
        margin-top: 16px;
        margin-bottom: 6px;
      }}
      h4 {{
        font-size: 10.2pt;
        font-weight: 700;
        color: {p.text_secondary};
        margin-top: 12px;
        margin-bottom: 4px;
      }}
      p {{
        margin-top: 4px;
        margin-bottom: 10px;
      }}
      ul, ol {{
        margin-top: 4px;
        margin-bottom: 10px;
        padding-left: 22px;
      }}
      li {{
        margin-bottom: 5px;
      }}
      code {{
        font-family: "Consolas", "Courier New", monospace;
        font-size: 9pt;
        background-color: {code_bg};
        color: {code_fg};
        padding: 1px 5px;
        border-radius: 4px;
      }}
      pre {{
        font-family: "Consolas", "Courier New", monospace;
        font-size: 9.2pt;
        background-color: {code_bg};
        color: {code_fg};
        border: 1px solid {code_border};
        border-radius: 8px;
        padding: 10px 14px;
        margin: 8px 0 12px 0;
      }}
      blockquote {{
        background-color: {quote_bg};
        border-left: 4px solid {quote_border};
        padding: 10px 14px;
        margin: 10px 0;
        border-radius: 6px;
      }}
      table {{
        width: 100%;
        border-collapse: collapse;
        margin: 10px 0 16px 0;
        font-size: 9.3pt;
      }}
      th {{
        background-color: {tbl_hdr_bg};
        color: {tbl_hdr_fg};
        font-weight: 700;
        text-align: left;
        padding: 7px 10px;
        border: 1px solid {code_border};
      }}
      td {{
        padding: 7px 10px;
        border: 1px solid {code_border};
        vertical-align: top;
      }}
      tr.alt td {{
        background-color: {tbl_alt_bg};
      }}
      hr {{
        border: none;
        border-top: 1px solid {h2_border};
        margin: 18px 0;
      }}
      a {{
        color: {link_color};
        text-decoration: none;
        font-weight: 600;
      }}
      .file-ref {{
        color: {link_color};
        font-weight: 700;
      }}
      .math {{
        font-family: "Cambria Math", "Segoe UI", serif;
        font-weight: 600;
      }}
    </style>
    """

    lines = md_text.splitlines()
    out: List[str] = ["<html><head>", css, "</head><body>"]

    in_code_block = False
    code_lines: List[str] = []
    in_table = False
    table_rows: List[List[str]] = []
    in_ul = False
    in_ol = False
    quote_lines: List[str] = []

    def _flush_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    def _flush_quote() -> None:
        nonlocal quote_lines
        if quote_lines:
            joined = "<br>".join(_format_inline_markdown(q) for q in quote_lines)
            out.append(f"<blockquote>{joined}</blockquote>")
            quote_lines = []

    def _flush_table() -> None:
        nonlocal in_table, table_rows
        if not in_table or not table_rows:
            in_table = False
            table_rows = []
            return
        out.append("<table>")
        headers = table_rows[0]
        out.append("<thead><tr>")
        for h_cell in headers:
            out.append(f"<th>{_format_inline_markdown(h_cell)}</th>")
        out.append("</tr></thead><tbody>")

        body_idx = 0
        for row in table_rows[1:]:
            # Skip markdown alignment row (e.g. | :--- | :---: |)
            if all(re.match(r"^:?-{2,}:?$", c.strip()) for c in row if c.strip()):
                continue
            cls_attr = " class='alt'" if (body_idx % 2 == 1) else ""
            out.append(f"<tr{cls_attr}>")
            for cell in row:
                out.append(f"<td>{_format_inline_markdown(cell)}</td>")
            out.append("</tr>")
            body_idx += 1
        out.append("</tbody></table>")
        in_table = False
        table_rows = []

    for raw_line in lines:
        line = raw_line.rstrip()

        # Fenced code blocks
        if line.strip().startswith("```"):
            _flush_lists()
            _flush_quote()
            _flush_table()
            if not in_code_block:
                in_code_block = True
                code_lines = []
            else:
                in_code_block = False
                out.append(f"<pre>{html.escape(chr(10).join(code_lines))}</pre>")
            continue

        if in_code_block:
            code_lines.append(line)
            continue

        # Blockquote
        if line.lstrip().startswith(">"):
            _flush_lists()
            _flush_table()
            q_content = line.lstrip()[1:].strip()
            if q_content:
                quote_lines.append(q_content)
            continue
        else:
            _flush_quote()

        # Table rows
        if line.strip().startswith("|") and line.strip().endswith("|"):
            _flush_lists()
            in_table = True
            cells = [c.strip() for c in line.strip()[1:-1].split("|")]
            table_rows.append(cells)
            continue
        else:
            _flush_table()

        # Empty line
        if not line.strip():
            _flush_lists()
            continue

        # Horizontal rule
        if re.match(r"^-{3,}$", line.strip()):
            _flush_lists()
            out.append("<hr>")
            continue

        # Headings
        m_h = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m_h:
            _flush_lists()
            level = len(m_h.group(1))
            h_text = m_h.group(2).strip()
            slug = re.sub(r"[^a-z0-9\-]+", "", h_text.lower().replace(" ", "-"))
            out.append(f"<a name='{slug}'></a><h{level}>{_format_inline_markdown(h_text)}</h{level}>")
            continue

        # Bullet list
        m_ul = re.match(r"^\s*[\*\-]\s+(.*)$", line)
        if m_ul:
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{_format_inline_markdown(m_ul.group(1))}</li>")
            continue

        # Numbered list
        m_ol = re.match(r"^\s*\d+\.\s+(.*)$", line)
        if m_ol:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{_format_inline_markdown(m_ol.group(1))}</li>")
            continue

        # Paragraph
        _flush_lists()
        out.append(f"<p>{_format_inline_markdown(line)}</p>")

    _flush_lists()
    _flush_quote()
    _flush_table()
    out.append("</body></html>")
    return "\n".join(out)


def split_markdown_sections(md_text: str) -> List[Tuple[str, str]]:
    """Split USER_GUIDE.md into top-level (## ...) sections for fast sidebar navigation."""
    sections: List[Tuple[str, str]] = [("📚 Complete User Guide (All Sections)", md_text)]

    lines = md_text.splitlines()
    intro_lines: List[str] = []
    current_title: Optional[str] = None
    current_lines: List[str] = []

    for line in lines:
        m_h2 = re.match(r"^##\s+(.*)$", line)
        if m_h2:
            h2_title = m_h2.group(1).strip()
            if h2_title.lower() == "table of contents":
                current_title = None
                current_lines = []
                continue
            if current_title is not None:
                sections.append((current_title, "\n".join(current_lines)))
            current_title = h2_title
            current_lines = [line]
        else:
            if current_title is None:
                intro_lines.append(line)
            else:
                current_lines.append(line)

    if current_title is not None and current_lines:
        sections.append((current_title, "\n".join(current_lines)))

    return sections


class UserGuideDialog(QDialog):
    """Dedicated SaaS Documentation Window for reading USER_GUIDE.md with Chapter Sidebar & Search."""

    def __init__(self, parent: QWidget | None = None, theme_mode: str = "LIGHT") -> None:
        super().__init__(parent)
        self._theme_mode = theme_mode.upper()
        self.setWindowTitle("MolSivDesigner — User Guide & Engineering Manual")
        self.resize(1140, 760)
        self.setStyleSheet(get_app_stylesheet(self._theme_mode))

        self._raw_markdown = self._load_markdown_file()
        self._sections = split_markdown_sections(self._raw_markdown)
        self._active_section_index = 0

        self._build_ui()
        self._render_current_section()

    @staticmethod
    def _load_markdown_file() -> str:
        if USER_GUIDE_PATH.exists():
            return USER_GUIDE_PATH.read_text(encoding="utf-8")
        return "# User Guide Not Found\n\nCould not locate `USER_GUIDE.md` in the project root directory."

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(12)

        # 1. Top Header Bar with Search Box
        self.hdr_card = QFrame()
        self.hdr_card.setObjectName("webCard")
        apply_card_shadow(self.hdr_card, self._theme_mode)
        hdr_layout = QHBoxLayout(self.hdr_card)
        hdr_layout.setContentsMargins(16, 10, 16, 10)
        hdr_layout.setSpacing(12)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        title_lbl = QLabel("📖  MolSivDesigner — User Guide & Engineering Manual")
        title_lbl.setObjectName("cardTitle")
        sub_lbl = QLabel("Interactive GPSA Chapter 20 workflow guide, worked example walkthrough & alert troubleshooting")
        sub_lbl.setObjectName("cardSubtitle")
        title_col.addWidget(title_lbl)
        title_col.addWidget(sub_lbl)
        hdr_layout.addLayout(title_col)
        hdr_layout.addStretch()

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 Search user guide (e.g. COS, Ergun, 3A, D_min)...")
        self.search_edit.setMinimumWidth(290)
        self.search_edit.textChanged.connect(self._on_search_text_changed)
        self.find_next_btn = QPushButton("Find Next")
        self.find_next_btn.setObjectName("secondaryBtn")
        self.find_next_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.find_next_btn.clicked.connect(self._find_next_match)

        hdr_layout.addWidget(self.search_edit)
        hdr_layout.addWidget(self.find_next_btn)
        root.addWidget(self.hdr_card)

        # 2. Main Split Content: Left Chapter Navigation List | Right Formatted Reader Card
        body_row = QHBoxLayout()
        body_row.setSpacing(12)

        # Left TOC Card
        self.toc_card = QFrame()
        self.toc_card.setObjectName("webCard")
        self.toc_card.setFixedWidth(285)
        apply_card_shadow(self.toc_card, self._theme_mode)
        toc_layout = QVBoxLayout(self.toc_card)
        toc_layout.setContentsMargins(10, 12, 10, 12)
        toc_layout.setSpacing(6)

        toc_hdr = QLabel("CHAPTERS & SECTIONS")
        toc_hdr.setObjectName("fieldLabel")
        toc_layout.addWidget(toc_hdr)

        self.chapter_list = QListWidget()
        self.chapter_list.setCursor(Qt.CursorShape.PointingHandCursor)
        for sec_title, _ in self._sections:
            self.chapter_list.addItem(QListWidgetItem(sec_title))
        self.chapter_list.setCurrentRow(0)
        self.chapter_list.currentRowChanged.connect(self._on_chapter_selected)
        toc_layout.addWidget(self.chapter_list, 1)
        body_row.addWidget(self.toc_card)

        # Right Reader Card
        self.reader_card = QFrame()
        self.reader_card.setObjectName("webCard")
        apply_card_shadow(self.reader_card, self._theme_mode)
        reader_layout = QVBoxLayout(self.reader_card)
        reader_layout.setContentsMargins(6, 6, 6, 6)

        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(False)
        self.browser.setFrameShape(QFrame.Shape.NoFrame)
        reader_layout.addWidget(self.browser, 1)
        body_row.addWidget(self.reader_card, 1)

        root.addLayout(body_row, 1)

        # 3. Footer Row
        footer = QHBoxLayout()
        path_lbl = QLabel(f"Source: {USER_GUIDE_PATH.name}")
        path_lbl.setObjectName("cardSubtitle")
        close_btn = QPushButton("Close User Guide")
        close_btn.setObjectName("secondaryBtn")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.accept)
        footer.addWidget(path_lbl)
        footer.addStretch()
        footer.addWidget(close_btn)
        root.addLayout(footer)

        self._style_chapter_list()

    def _style_chapter_list(self) -> None:
        p = get_palette(self._theme_mode)
        self.chapter_list.setStyleSheet(
            f"""
            QListWidget {{
                background: transparent;
                border: none;
                outline: 0;
                font-size: 9pt;
                font-weight: 600;
            }}
            QListWidget::item {{
                padding: 8px 10px;
                border-radius: 7px;
                margin-bottom: 3px;
                color: {p.text_secondary};
            }}
            QListWidget::item:hover {{
                background-color: {p.bg_badge};
                color: {p.text_primary};
            }}
            QListWidget::item:selected {{
                background-color: {p.accent_primary};
                color: #ffffff;
                font-weight: 700;
            }}
            """
        )

    def set_theme(self, mode: str) -> None:
        self._theme_mode = mode.upper()
        self.setStyleSheet(get_app_stylesheet(self._theme_mode))
        apply_card_shadow(self.hdr_card, self._theme_mode)
        apply_card_shadow(self.toc_card, self._theme_mode)
        apply_card_shadow(self.reader_card, self._theme_mode)
        self._style_chapter_list()
        self._render_current_section()

    def _on_chapter_selected(self, row: int) -> None:
        if 0 <= row < len(self._sections):
            self._active_section_index = row
            self._render_current_section()

    def _render_current_section(self) -> None:
        _, md_chunk = self._sections[self._active_section_index]
        styled_html = markdown_to_styled_html(md_chunk, self._theme_mode)
        self.browser.setHtml(styled_html)

    def _on_search_text_changed(self, query: str) -> None:
        q = query.strip()
        if not q:
            return
        # Move cursor to start and find first occurrence
        cursor = self.browser.textCursor()
        cursor.movePosition(cursor.MoveOperation.Start)
        self.browser.setTextCursor(cursor)
        found = self.browser.find(q)
        if not found and self._active_section_index != 0:
            # Switch to full guide view if searching for a term in another chapter
            self.chapter_list.setCurrentRow(0)
            self.browser.find(q)

    def _find_next_match(self) -> None:
        q = self.search_edit.text().strip()
        if not q:
            return
        if not self.browser.find(q):
            # Wrap around to top of document
            cursor = self.browser.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            self.browser.setTextCursor(cursor)
            self.browser.find(q)
