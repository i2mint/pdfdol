# About this build

This documentation was built on **2026-12-29 20:34 UTC** from commit 8cb8e6f on branch master, for **pdfdol 0.1.42** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 8cb8e6f6cebbb2ae02d313d630e86e0508504fc5 |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/i2mint/pdfdol         |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/pdfdol                                                                 |
| Run          | 52607980787                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | 8cb8e6f6cebbb2ae02d313d630e86e0508504fc5 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.36  |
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

Latest release: 0.1.42, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/i2mint/pdfdol && cd pdfdol
git checkout 8cb8e6f6cebbb2ae02d313d630e86e0508504fc5
pip install "epythet==0.2.36"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
