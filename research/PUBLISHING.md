# Research notes and publishing

### Selected portfolio studies

- [FAST-LIO2 — Understanding LiDAR–Inertial Odometry](portfolio/FAST-LIO2%20Study.md)
- [Localization with Livox MID-360 — A Study of the Options](portfolio/Livox%20MID-360%20Localization%20Study.md)

These focused editions appear in the portfolio with the **Research & Study Notes** tag. They explain the reading and its limitations without robot-specific implementation code. Edit these editions to update their portfolio articles; the original localization notes remain outside the feed.

Research Markdown must explicitly set `publish: true` in frontmatter to enter the feed. Setting `draft: true`, setting `publish: false`, or removing the opt-in excludes it on the next run. Reference folders (`reference/` and `references/`), PDFs, and README/index files are always excluded. Unfinished studies should stay without the opt-in.

Commit and push publication changes to `portfolio-publications`; the **Publish portfolio articles** workflow writes `articles.json` on that same branch. The live portfolio reads that branch, and source links open its Markdown files. Keep portfolio publication changes on this branch. The old `portfolio-articles` feed is no longer the website's source. No portfolio deployment is needed. Check changes locally with:

```sh
python3 -m unittest discover -s .github/scripts -p 'test_*.py'
python3 .github/scripts/export_portfolio_articles.py /tmp/portfolio-articles.json
```

### Working notes

Record the source, research question, assumptions, method, and findings.
Distinguish published results from observations made during lab experiments.

Keep Markdown notes and their PDF exports together in the topic's `notes/`
directory, and source papers in `papers/`. Use descriptive paper filenames and
retain version identifiers when available. General books belong under
`references/<topic>/`. Update the topic index and this guide when adding material.

Use the [research note template](../templates/notes/Research.md) for new
entries.

[Back to the repository guide](../README.md)
