# Report (ECEN 331): LaTeX source

IEEE conference format (`IEEEtran`). Started 2026-12-05 as a trial: if editing here turns out
too awkward, switch (see "Switching" below).

## Layout
- `main.tex`: preamble, title, the section order. `\drafttrue` shows blue notes and red TODOs;
  set `\draftfalse` for submission (notes and TODOs disappear).
- `sections/*.tex`: one file per section, mostly plain prose. Edit these.
- `figures/`: figure files (PNG/PDF) copied in from the eval outputs. `\placeholderfig{ID}{...}`
  marks a figure that doesn't exist yet.
- `../references.bib`: shared bibliography; cite with `\cite{key}` (keys in `../references.md`).

## Build
`./build.sh` → `main.pdf` (needs `texlive-latex-extra texlive-publishers texlive-science`; in the
dev container or on the host). Or zip this folder plus `../references.bib` (fix the
`\bibliography{../references}` path to `references`) and upload to Overleaf (New Project → Upload).

`main.pdf` is not tracked. The published copy is `../report.pdf`; after a change to the paper, rebuild
and run `cp main.pdf ../report.pdf`.

## Editing without touching LaTeX
Comment on the PDF or describe the change in chat; Claude edits the `.tex`. Prose is plain text:
`\cite{key}` for citations, `\SI{3}{cm}` for units, `--` for ranges, `\%` for percent.

## Switching
- To Word / Google Docs: `pandoc main.tex --bibliography=../references.bib --citeproc -o report.docx`
  (figures and tables come across; then open in Word or upload to Drive).
- To Markdown (blog): `pandoc main.tex -t gfm -o report.md`.
