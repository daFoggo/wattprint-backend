# Diagram redo brief (user order, 2026-12-02)

The user rejected every earlier diagram: they did not follow the diagram-design skill (default palette instead of the wattprint profile, no plan line, one 960 px size for every destination, hand-written SVG, type references not read). Redo ALL diagrams in all four repos, old and new, including those used in READMEs.

## Mandatory process (skill: ~/.agents/skills-library/diagram-design/SKILL.md; follow it literally)
1. Read SKILL.md fully, then references/style-guide.md is NOT used directly: the project marker /D/Dev_Projects/project-wattprint/.diagram-design selects profile "wattprint" (~/.diagram-design/profiles/wattprint.md: green accent, Geist titles). Read references/profiles.md and apply that profile. Never default tangerine/blue.
2. For each diagram: decide visual type from the skill's table, and LOAD that type's references/type-*.md (and semantic-patterns.md / layout-budget.md / output-spec.md when relevant) before drawing.
3. Write the plan line first (SKILL.md "Confirm before drawing"): type, size preset, what the complexity budget forces out. Collect all plan lines in plan.md in this folder.
4. Size preset by destination (output-spec.md): README / docs page = doc-inline (960x600) or doc-wide (1280x720); SOA Word report (printed A4) = print-a4-landscape (1120x792); slides = slide-16x9 (1280x720, presentation type ramp). Same content for two destinations = two exports from separately laid-out HTML, never a scaled copy. Smallest label must meet the skill floors (check the type ramp in output-spec.md); report figures must stay >= 7 pt once placed on the page.
5. Source of truth is the HTML file; the SVG/PNG are produced from it with scripts/export_svg.py / export_png.py (skill scripts dir). Do not hand-author .svg.
6. Density target 4/10, one idea per diagram, above 9 nodes split into overview + detail. Accent only on 1-2 focal nodes. Every arrow carries information.
7. Facts come from the real code/audits (docs/work/2026-12-02-docs-rebuild/audit/*.md, docs/system/architecture, docs/system/database/design.md, code), NOT from the old diagram or its colours/layout. Old files are reference for what was shown, nothing more; redraw from scratch, then delete the old file once the new one passes.
8. Validate every diagram: python <skill>/scripts/self_check.py <html> and verify_geometry.py <html> must be clean; render with headless Chrome and LOOK at the PNG (Read it) for overlaps, clipped text, empty areas; fix before moving on.
9. Update every markdown reference (README, docs, report chapters) to the new files and alt text; run wattprint-fastapi/docs/work/2026-12-02-docs-rebuild/check_links.py (links mode) where applicable. Remove duplicates (two diagrams of the same view = keep one).
10. Vietnamese labels with diacritics, UTF-8. No commit, no push; the lead commits. Report: list of files, plan lines, validator output, what you left out.
