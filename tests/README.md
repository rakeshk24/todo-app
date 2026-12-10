<!-- coderabbit-ai-generated:v1 -->

# Running the bulk action tests

From the repository root, activate your Python virtual environment and install the Python dependencies. Install [mise](https://mise.jdx.dev/) to provision the Node.js version pinned in `mise.toml`.

```sh
python -m pip install -r requirements.txt
mise trust mise.toml
mise install node
mise exec -- python -m unittest discover -s tests -p test_bulk_action.py -v
```

Unittest discovery includes the bulk bar scenario. The Python test passes the rendered Flask page to `tests/bulk_bar_scenario.cjs` via standard input, and `mise exec` puts the pinned `node` executable on PATH. The scenario uses Node.js built-in modules; no npm install is needed.
