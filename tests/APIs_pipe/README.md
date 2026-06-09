# tests/apis_pipe

Tests for the `scripts/apis_pipe` pipeline. Run all commands from the **project root**.

## Prerequisites

Most tests require a `.env` file at the project root with real credentials. 

Required variables:
- `ENTREZ_EMAIL` — your email address (required by NCBI for GenBank access)
- `TROPICOS_API_KEY` — free key from [services.tropicos.org](https://services.tropicos.org/help?requestkey)

Verify your `.env` is configured correctly:

```bash
pytest tests/apis_pipe/test_env_configured.py -v
```

---

## Running the tests

### All unit tests for base template (no network, no fixtures needed)

```bash
pytest tests/apis_pipe/test_base.py -v
```

### All unit tests for a specific API (requires fixtures)

Unit tests use saved fixture files instead of live network calls. If fixtures have not been generated yet, the tests will be skipped. See [Generating fixtures](#generating-fixtures) below.

```bash
# Run unit tests only (skip integration)
pytest tests/apis_pipe/ -m "not integration" -v

# Run a single API's unit tests
pytest tests/apis_pipe/test_gbif.py -m "not integration" -v
```

### Integration tests (live network calls)

#### Connectivity checks (basic online check)

Verify that each API endpoint is reachable before running integration tests:

```bash
pytest tests/apis_pipe/test_connectivity.py -v
```

#### Returned formatting checks (format is as expected check)

Integration tests make real HTTP requests and require internet access.

```bash
# All integration tests
pytest tests/apis_pipe/ -m integration -v

# One API
pytest tests/apis_pipe/test_gbif.py -m integration -v
```

### Everything

```bash
pytest tests/apis_pipe/ -v
```

---

## Generating fixtures

Unit tests load pre-saved API responses from `tests/apis_pipe/fixtures/`. Generate them by making real API calls once:

```bash
# All APIs and all scenarios
python tests/apis_pipe/generate_fixtures.py

# One API only
python tests/apis_pipe/generate_fixtures.py --api gbif

# One API, one scenario (accepted | synonym_a | synonym_b | nonexistent)
python tests/apis_pipe/generate_fixtures.py --api gbif --scenario accepted

# All Symbiota portals
python tests/apis_pipe/generate_fixtures.py --api symbiota

# One Symbiota portal
python tests/apis_pipe/generate_fixtures.py --api symbiota/mycoportal
```

After generating, review the files in `tests/apis_pipe/fixtures/` before committing them.

---

## Test files at a glance

| File | What it tests | Network? |
|---|---|---|
| `test_base.py` | `SpeciesAPI` base class helpers (`_is_empty`, `_is_infraspecific`, `_format_row`) | No |
| `test_env_configured.py` | `.env` file presence and valid credentials | No |
| `test_API_online.py` | Live connectivity to all API endpoints | Yes |
| `test_gbif.py` | `GBIFAPI` unit + integration tests | Integration only |
| `test_col.py` | `COLAPI` unit + integration tests | Integration only |
| `test_genbank.py` | `GenBankAPI` unit + integration tests | Integration only |
| `test_index_fungorum.py` | `IndexFungorumAPI` unit + integration tests | Integration only |
| `test_mushroomobs.py` | `MushroomObserverAPI` unit + integration tests | Integration only |
| `test_symbiota.py` | `SymbiotaAPI` unit + integration tests | Integration only |
| `test_tropicos.py` | `TropicosAPI` unit + integration tests | Integration only |
