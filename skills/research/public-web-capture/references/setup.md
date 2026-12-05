# Local capture runtime

Codex and Hermes use the same local browser tools. From the installed skill directory, create the Python environment and install the Chromium build matched to Playwright. Use Python 3.12 for the tested configuration.

```sh
runtime="$HOME/.local/share/dustwave/public-web-capture"
python3.12 -m venv "$runtime/venv"
"$runtime/venv/bin/python" -m pip install -r requirements.txt
"$runtime/venv/bin/python" -m playwright install --only-shell chromium
```

Camoufox uses the Firefox driver in that environment. On Apple Silicon, download the official `camoufox-159.0-beta.44-mac.arm64.zip` release into a temporary directory. The following verifies the tested archive and installs it into a fresh directory. Run it once from the directory containing the download.

```sh
(
  set -eu
  archive=camoufox-159.0-beta.44-mac.arm64.zip
  echo "c4a14d86df43703913247d82fe48878a1bc64e36580cdcf5f977c2badc3a4ff4  $archive" | shasum -a 256 -c -
  target="$runtime/camoufox-159.0-beta.44"
  mkdir "$target"
  ditto -x -k "$archive" "$target"
)
```

On other hosts point `PUBLIC_WEB_CAPTURE_CAMOUFOX` at the matching release executable. The Apple Silicon configuration was exercised with both installed skills. [Camoufox release assets](https://github.com/daijro/camoufox/releases/tag/v159.0-beta.44)
