# Startship branding

The shared source for the Startship dashboard, landing page, and docs. Build
with a snapshot of this repository and serve the selected files from your own
deployment. Do not fetch from GitHub at runtime.

## Choose an asset

| Use | Repository paths |
| --- | --- |
| Theme-colored dashboard mark or logo | `assets/svg/mark-currentcolor.svg`, `assets/svg/logo-currentcolor.svg` |
| Fixed lime branding on dark surfaces | `assets/svg/mark-brand.svg`, `assets/svg/logo-brand.svg` (lime mark, white wordmark) |
| Monochrome logo or mark | `assets/svg/{logo,mark}-on-{light,dark}.svg` (variant names describe the background) |
| App icon | `assets/svg/app-icon-lime.svg`, `assets/svg/app-icon-dark.svg` |
| Browser and install icons | `assets/favicon/` (SVG, ICO, PNG sizes, and `site.webmanifest`) |
| Social sharing and profile images | `assets/social/{og-image,github-social-preview,avatar}.{png,jpg,webp}` |
| Other raster exports and kit reference | `assets/{png,jpg,webp}/`, `assets/branding.{png,jpg}` |
| CSS custom properties | `assets/tokens.css` |

Inline the `currentColor` SVGs so they inherit the surrounding CSS `color`;
loading them through an `<img>` does not inherit the page's color. Keep the
install icon PNGs next to `site.webmanifest` when copying the favicon bundle.
Point Open Graph metadata at the deployed image URL on your own domain.

## Manifest and compatibility

[`manifest.json`](manifest.json) is the machine-readable inventory;
[`manifest.schema.json`](manifest.schema.json) is its JSON Schema (Draft 2020-12).

- `version`: the semantic version of the shared branding contract.
- `tokens`: named hex colors, also available as `--startship-<name>` CSS
  properties: lime `#BEF264`, ink `#0D1112`, white `#FFFFFF`, and
  lime-on-light `#4D7C0F` for text and links on light surfaces.
- `assets`: each entry has a unique stable `id`, a repository-relative
  `path`, a `format` matching its extension, `size` in pixels as
  `{ "width": ..., "height": ... }` (largest frame for ICO; `null` for CSS
  and web manifests), `colorMode` (`fixed` or `currentColor`), and a
  human-readable `intendedUse`.

Bump the manifest version for branding changes: patch for compatible asset
revisions, minor for compatible additions, and major for breaking changes.
Removing or renaming a published ID or path is breaking; keep existing paths
and IDs available on `main` and coordinate migrations with all three teams
before making a breaking change. The version describes compatibility; consumers
build from a commit of `main`, not from a tag or release.

## Consume at build time

Fetch `main` once per build, then read every file from that same commit. Record
the commit SHA in the build output or logs. If the fetch fails (for example,
offline), use one complete local snapshot retained by the consumer, not a mix
of old and new files. Seed the fallback from a known-good snapshot, commit or
cache it with its `REVISION` file, and refresh it as needed.

Example POSIX build step, run from the consumer's repository root:

```sh
set -eu
remote=https://github.com/sammwyy/startship-branding.git
fallback=vendor/startship-branding # assets/, manifest files, and REVISION
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git init -q "$work/repo"

if git -C "$work/repo" fetch --quiet --depth=1 "$remote" refs/heads/main; then
  revision=$(git -C "$work/repo" rev-parse FETCH_HEAD)
  git -C "$work/repo" checkout --quiet --detach "$revision"
  branding="$work/repo"
else
  echo "Could not fetch Startship branding; using the local snapshot" >&2
  branding="$fallback"
  revision=$(cat "$fallback/REVISION")
fi
printf 'Startship branding revision: %s\n' "$revision"

# Copy the files your build uses before the temporary checkout is removed.
mkdir -p public/branding/favicon
cp "$branding/assets/svg/logo-brand.svg" "$branding/assets/tokens.css" public/branding/
cp "$branding"/assets/favicon/* public/branding/favicon/
```

For a site rooted at `/`, link the copied bundle with
`<link rel="icon" href="/branding/favicon/favicon.svg" type="image/svg+xml">`
and `<link rel="manifest" href="/branding/favicon/site.webmanifest">`. Adjust
the public URLs if your site has a base path.

## Validate changes

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r scripts/requirements.txt
python scripts/validate.py
```
