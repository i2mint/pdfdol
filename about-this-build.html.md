# About this build

This documentation was built on **2026-12-23 14:48 UTC** from commit 665be03 on branch master, for **pdfdol 0.1.41** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.1.41) is behind the latest release on PyPI (0.1.42): `pip install pdfdol` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 665be03068a17d5dfbabdd1e39ca881235db741e |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/i2mint/pdfdol         |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/pdfdol                                                                 |
| Run          | 51360123137                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | 665be03068a17d5dfbabdd1e39ca881235db741e (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme pydata_sphinx_theme) |
| accent        | #006883                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.1.42, newer than the documented version (0.1.41).

## Reproduce

```bash
git clone https://github.com/i2mint/pdfdol && cd pdfdol
git checkout 665be03068a17d5dfbabdd1e39ca881235db741e
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
