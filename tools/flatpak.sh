#!/bin/bash
# SPDX-FileCopyrightText: Copyright (c) 2026 misc-de
# SPDX-License-Identifier: MIT
# Builds the Flatpak and offers it: in the signed Flatpak repository on
# GitHub Pages (https://misc-de.github.io/PhoneBridge/), from where
# "flatpak update" gets it, and as a file of the GitHub release.
#
#   tools/flatpak.sh                   build build/flatpak/PhoneBridge-<version>.flatpak
#   tools/flatpak.sh --release NOTES   build it, publish it in the repository and as the
#                                      release of this version, with the text in the file NOTES;
#                                      only when everything is committed and pushed
#   tools/flatpak.sh --repo FILE       only put the app in FILE (a .flatpak of a release)
#                                      into the repository and publish that
#
# The repository is signed with the key in ~/.local/share/phonebridge-flatpak
# (PHONEBRIDGE_FLATPAK_GPGHOME); its public half is flatpak/<id>.gpg and the
# GPGKey of flatpak/<id>.flatpakrepo. Whoever loses that key cannot update
# the installed apps any more: keep a copy of the folder.
set -euo pipefail
cd "$(dirname "$0")/.."

id=io.github.miscde.PhoneBridge
slug=misc-de/PhoneBridge
site=https://misc-de.github.io/PhoneBridge
flathub=https://dl.flathub.org/repo/flathub.flatpakrepo
out=build/flatpak
public=$out/public              # the signed repository, kept between releases
arch=$(flatpak --default-arch)
ref=app/$id/$arch/master
gpghome=${PHONEBRIDGE_FLATPAK_GPGHOME:-$HOME/.local/share/phonebridge-flatpak}

die() { echo "Error: $*" >&2; exit 1; }
msg() { echo "==> $*" >&2; }

mode=build notes='' file=''
case ${1:-} in
    '') ;;
    --release) mode=release notes=${2:-}; [[ -s $notes ]] || die "--release takes a file with the release notes" ;;
    --repo) mode=repo file=${2:-}; [[ -f $file ]] || die "--repo takes a .flatpak file" ;;
    -h|--help) sed -n '4,19p' "$0" | sed 's/^# \?//'; exit 0 ;;
    *) die "unknown option $1, see --help" ;;
esac

version=$(sed -n 's/^VERSION = "\(.*\)"$/\1/p' phonebridge/__init__.py)
[[ -n $version ]] || die "no VERSION in phonebridge/__init__.py"
grep -q "<release version=\"$version\"" "data/$id.metainfo.xml" ||
    die "no release $version in data/$id.metainfo.xml"
bundle=$out/PhoneBridge-$version.flatpak

# The key that signs must be the one the installed apps trust
check_key() {
    key=$(gpg --homedir "$gpghome" --list-secret-keys --with-colons 2>/dev/null |
        awk -F: '/^fpr/ && !n++ {print $10}')
    [[ -n $key ]] || die "no signing key in $gpghome"
    cmp -s <(gpg --homedir "$gpghome" --export "$key") "flatpak/$id.gpg" ||
        die "the key in $gpghome is not flatpak/$id.gpg"
    [[ $(base64 -w0 "flatpak/$id.gpg") == "$(sed -n 's/^GPGKey=//p' "flatpak/$id.flatpakrepo")" ]] ||
        die "flatpak/$id.gpg is not the GPGKey of flatpak/$id.flatpakrepo"
}

# A new checkout has no repository yet: the published one goes on
fetch_public() {
    [[ ! -d $public/objects ]] || return 0
    ostree init --repo="$public" --mode=archive-z2
    curl -fsSL -o /dev/null "$site/repo/config" 2>/dev/null || return 0
    msg "Fetching the published repository"
    ostree --repo="$public" remote add --if-not-exists --gpg-import="flatpak/$id.gpg" pages "$site/repo"
    ostree --repo="$public" pull --mirror --depth=2 pages "$ref"
    ostree --repo="$public" remote delete pages
}

# signed REF: whether its commit in the public repository has a signature
signed() { [[ $(ostree --repo="$public" show "$1") =~ Found\ [0-9]+\ signature ]]; }

# sign_into_public REPO: the app from REPO, not its Debug extension
sign_into_public() {
    local gpgargs=(--gpg-sign="$key" --gpg-homedir="$gpghome") r
    fetch_public
    msg "Signing the app into $public"
    ostree --repo="$1" summary --update
    ostree --repo="$public" pull-local "$1" "$ref"
    [[ $(ostree --repo="$public" rev-parse "$ref") == "$(ostree --repo="$1" rev-parse "$ref")" ]] ||
        die "$public did not get the app"
    signed "$ref" || flatpak build-sign "$public" "$id" master --arch="$arch" "${gpgargs[@]}"
    # A delta made before the signature would carry the unsigned commit
    rm -rf "$public/deltas" "$public/delta-indexes"
    flatpak build-update-repo --generate-static-deltas --prune --prune-depth=2 "${gpgargs[@]}" "$public"
    # AppStream commits are signed only when their content changed
    for r in $(ostree --repo="$public" refs); do
        ! signed "$r" || continue
        ostree --repo="$public" gpg-sign --gpg-homedir="$gpghome" \
            "$(ostree --repo="$public" rev-parse "$r")" "$key"
    done
    flatpak build-update-repo "${gpgargs[@]}" "$public"
}

# The branch gh-pages: one commit, no history, put together outside the
# working tree
push_pages() {
    local dir=$out/pages shown
    shown=$(ostree --repo="$public" cat "$ref" "/files/share/metainfo/$id.metainfo.xml" |
        sed -n 's/.*<release version="\([^"]*\)".*/\1/p' | sed -n 1p)
    rm -rf "$dir"
    mkdir -p "$dir"
    touch "$dir/.nojekyll"
    cp -r "$public" "$dir/repo"
    # git keeps no empty folders, and nobody needs the lock files
    rm -rf "$dir/repo/tmp" "$dir/repo/.lock"
    cp "flatpak/$id.flatpakrepo" "flatpak/$id.gpg" "$dir/"
    cp "data/icons/$id-128.png" "$dir/$id.png"
    cat > "$dir/index.html" <<HTML
<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PhoneBridge – Flatpak repository</title>
<style>body{font-family:system-ui,sans-serif;max-width:46rem;margin:3rem auto;padding:0 1rem;line-height:1.5}
code,pre{background:#f4f4f4;border-radius:4px}pre{padding:1rem;overflow:auto}code{padding:.1rem .3rem}
@media(prefers-color-scheme:dark){body{background:#1c1c1c;color:#e6e6e6}code,pre{background:#2b2b2b}a{color:#8ab4f8}}</style>
</head><body>
<h1>PhoneBridge</h1>
<p>Your Linux phone on your Linux desktop. Signed Flatpak repository for <b>$arch</b>.</p>
<h2>Install</h2>
<pre>flatpak remote-add --user --if-not-exists flathub $flathub
flatpak remote-add --user --if-not-exists phonebridge $site/$id.flatpakrepo
flatpak install --user phonebridge $id
flatpak run $id</pre>
<p>Flathub provides the GNOME runtime the app runs on. Updates from then on with <code>flatpak update</code>.</p>
<p>Source: <a href="https://github.com/$slug">github.com/$slug</a>.</p>
</body></html>
HTML
    git init -q -b gh-pages "$dir"
    git -C "$dir" config user.name "$(git config user.name)"
    git -C "$dir" config user.email "$(git config user.email)"
    git -C "$dir" add -A
    git -C "$dir" commit -q -m "Flatpak repository of PhoneBridge $shown"
    git -C "$dir" push -qf "$(git remote get-url origin)" gh-pages
    rm -rf "$dir"
    # GitHub may switch Pages on by itself for a new gh-pages; the POST then fails
    if ! gh api "repos/$slug/pages" >/dev/null 2>&1; then
        gh api -X POST "repos/$slug/pages" -f 'source[branch]=gh-pages' -f 'source[path]=/' >/dev/null 2>&1 ||
            gh api "repos/$slug/pages" >/dev/null || die "GitHub Pages could not be switched on"
    fi
    msg "PhoneBridge $shown pushed, at $site/ within a few minutes"
}

if [[ $mode != build ]]; then check_key; fi
mkdir -p "$out"

if [[ $mode == repo ]]; then
    incoming=$out/incoming
    rm -rf "$incoming"
    ostree init --repo="$incoming" --mode=archive-z2
    flatpak build-import-bundle --no-update-summary "$incoming" "$file"
    sign_into_public "$incoming"
    rm -rf "$incoming"
    push_pages
    exit
fi

if [[ $mode == release ]]; then
    [[ -z $(git status --porcelain) ]] || die "uncommitted changes, a release must match its commit"
    git fetch -q origin
    [[ $(git rev-parse HEAD) == "$(git rev-parse origin/main)" ]] || die "HEAD is not what is on origin/main"
    ! gh release view "v$version" -R "$slug" >/dev/null 2>&1 || die "there is a release v$version already"
fi

msg "Building PhoneBridge $version"
flatpak-builder --force-clean --user --install-deps-from=flathub --disable-updates \
    --repo="$out/repo" build-flatpak "flatpak/$id.yml"

if [[ $mode == build ]]; then
    flatpak build-bundle --runtime-repo="$flathub" "$out/repo" "$bundle" "$id"
    msg "Done: $bundle"
    exit
fi

sign_into_public "$out/repo"
# Signed and with the repository's address: an app installed from the file
# gets its updates from the repository, too
flatpak build-bundle --runtime-repo="$flathub" --repo-url="$site/repo/" --gpg-keys="flatpak/$id.gpg" \
    "$public" "$bundle" "$id"
push_pages
gh release create "v$version" "$bundle" -R "$slug" --target "$(git rev-parse HEAD)" \
    --title "PhoneBridge $version" --notes-file "$notes"
