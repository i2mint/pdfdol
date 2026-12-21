# About this build

This documentation was built on **2026-12-21 09:27 UTC** from commit 4e977ce on branch master, for **pdfdol 0.1.40** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.1.40) is behind the latest release on PyPI (0.1.41): `pip install pdfdol` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 4e977ceea623d127e2d1a7df6685d6b2de0b8ec5 |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/i2mint/pdfdol         |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/pdfdol                                                                 |
| Run          | 50769528590                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | 4e977ceea623d127e2d1a7df6685d6b2de0b8ec5 (in the history of the built commit) |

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

Latest release: 0.1.41, newer than the documented version (0.1.40).

## Reproduce

```bash
git clone https://github.com/i2mint/pdfdol && cd pdfdol
git checkout 4e977ceea623d127e2d1a7df6685d6b2de0b8ec5
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
