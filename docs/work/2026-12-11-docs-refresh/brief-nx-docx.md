# Change to the Word report (owner, 2026-12-11)

The owner now wants `docs/course/web/report/bao-cao-web-wattprint.docx` rebuilt from the updated markdown, not
patched. This replaces the "change it surgically" paragraph of `brief-nx.md`.

1. Update `report/ch01..ch08.md` first. Before that, diff the current docx text against the markdown
   (`uv run --with python-docx` to dump paragraphs): text the owner added or changed by hand in the docx and that
   is still true goes into the markdown, so the rebuild keeps it.
2. Build from the template `docs/course/web/template/bao-cao-ptit.docx` (read its `README.md`: cover, front matter
   styles `Front Heading`, `Heading 1..4` with auto numbering, captions via the caption styles, table style
   `Bảng báo cáo`, `Mã nguồn`, `Ghi chú`). Copy the filled cover and the front matter values (group 05, class
   RIPT1411-20261-02, lecturer, members, date) from the current docx. No AI declaration section. Remove every
   `Hướng dẫn (xóa trước khi nộp)` paragraph and every yellow `Điền vào` highlight.
3. Commit the build script as `docs/course/web/report/build_docx.py` (run with `uv run`, inline script deps), so
   the next rebuild is one command. Images come from `report/img/`.
4. Check: open the result with Word (COM, `Documents.Open` then `ExportAsFixedFormat` to a temp PDF), count pages:
   at most 20 content pages (cover, TOC, references excluded). Update the TOC and figure/table lists in Word before
   saving (`TablesOfContents(1).Update()`, `TablesOfFigures`). Look at a few rendered pages (cover, one chapter
   start, a table, a figure). Report the page count in `worker_done`.
