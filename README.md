# IAMScope | SecurityAtlas

Trace why a fictional AWS IAM user can or cannot read an S3 object. Open a case, choose a request, inspect the policy statements behind the decision, and compare it with the remediated policy.

The four cases demonstrate least privilege, explicit denial, permissions boundaries, and the same-account exception for bucket policies that grant access directly to a user ARN. Fixtures are synthetic. Findings are validated against the documented IAMScope model. See the [model and limitations](docs/model.md) and [fixture provenance](fixtures/README.md).

## Run in Codex Cloud

From the repository root with Python 3.12 and Node.js 24:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip==26.3
.venv/bin/python -m pip install -r requirements-dev.txt
npm --cache /tmp/iamscope-npm --prefix frontend ci
.venv/bin/python -m iamscope.export
```

Run the API and frontend in separate terminals:

```bash
.venv/bin/python -m uvicorn iamscope.api:app --host 127.0.0.1 --port 8010
```

```bash
npm --prefix frontend run dev -- --host 0.0.0.0
```

Open the frontend on port 5173. Select a research case and use **Scenario workbench** to edit a copy of its synthetic comparison JSON. Vite forwards the comparison to the local API. FastAPI also provides an OpenAPI schema and interactive docs on port 8010.

- `POST /compare` accepts the `input` from any fixture. It compares both policy sets against the same ordered requests.
- `POST /evaluate` accepts the same `schema_version`, `account`, and `bucket` fields, plus one `request` and one `policies` object. Responses include the rule identifier, matching policy statements, and a graph derived from the evidence. An unsupported decision indicates that an input requires semantics outside the model. HTTP 422 means the request body failed schema validation.

## Verify and build

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m iamscope.export
npm --prefix frontend run check
npm --prefix frontend run build
cd frontend
PLAYWRIGHT_BROWSERS_PATH=/tmp/iamscope-browsers npx playwright install chromium
PLAYWRIGHT_BROWSERS_PATH=/tmp/iamscope-browsers npm test
```

If a trusted system Chromium is already available, set `IAMSCOPE_CHROMIUM` to its executable path when running `npm test`. The smoke test serves the build under a repository-style URL path and checks the comparison with the API disconnected.

## Publish the case explorer

Set **Settings → Pages → Build and deployment → Source** to **GitHub Actions**. The workflow validates pull requests and deploys the static case explorer from `main`. On GitHub Free, GitHub Pages requires a public repository. The production build reads precomputed decisions and runs without a server or AWS credentials.

Later research will cover SCP inheritance, cross-account trust, and STS session authorization in separate cases.
