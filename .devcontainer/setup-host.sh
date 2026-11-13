#!/usr/bin/env bash
# Set up an Ubuntu 24.04 host for the a1-humble-dev container.
#
# Safe to re-run: each step checks whether it is already done and skips it.
# Run as your normal user (not root); it calls sudo where needed.
#
#   .devcontainer/setup-host.sh            # full setup
#   .devcontainer/setup-host.sh --no-build # skip pulling/building the image
#
# After it finishes: open this repo folder in VS Code and run
# "Dev Containers: Reopen in Container".

set -euo pipefail

DO_BUILD=1
for arg in "$@"; do
  case "$arg" in
    --no-build) DO_BUILD=0 ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
DATA_DIR="$(dirname "$REPO_DIR")/data"
IMAGE_TAG="a1-humble-dev"

step() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
ok()   { printf '    \033[32mok:\033[0m %s\n' "$*"; }
warn() { printf '    \033[33mwarn:\033[0m %s\n' "$*"; }
die()  { printf '\033[31merror:\033[0m %s\n' "$*" >&2; exit 1; }

[[ $EUID -ne 0 ]] || die "Run as your normal user, not root."

# --- 1. Host checks ---------------------------------------------------------
step "Checking host OS"
. /etc/os-release
if [[ "${ID:-}" != "ubuntu" ]]; then
  die "This script targets Ubuntu (found: ${PRETTY_NAME:-unknown})."
fi
[[ "${VERSION_ID:-}" == "24.04" ]] && ok "$PRETTY_NAME" \
  || warn "Tested on Ubuntu 24.04; found $PRETTY_NAME. Continuing."

# --- 2. Docker CE from Docker's official apt repo ---------------------------
# Not the snap: snap Docker's confinement breaks bind mounts outside $HOME.
step "Docker Engine"
if command -v snap >/dev/null && snap list docker >/dev/null 2>&1; then
  die "Snap Docker is installed. Remove it first: sudo snap remove docker"
fi
if command -v docker >/dev/null && dpkg -s docker-ce >/dev/null 2>&1; then
  ok "docker-ce already installed ($(docker --version))"
else
  sudo apt-get update
  sudo apt-get install -y ca-certificates curl
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  sudo chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
https://download.docker.com/linux/ubuntu ${UBUNTU_CODENAME:-$VERSION_CODENAME} stable" \
    | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
  sudo apt-get update
  sudo apt-get install -y docker-ce docker-ce-cli containerd.io \
    docker-buildx-plugin docker-compose-plugin
  ok "installed $(docker --version)"
fi
sudo systemctl enable --now docker >/dev/null 2>&1 || true

# --- 3. docker group (run docker without sudo) ------------------------------
step "docker group membership"
if ! getent group docker | grep -qw "$USER"; then
  sudo usermod -aG docker "$USER"
  warn "Added $USER to the docker group. Log out and back in (or reboot),"
  warn "then re-run this script to continue."
  exit 0
fi
if ! docker info >/dev/null 2>&1; then
  warn "$USER is in the docker group, but this session doesn't have it yet."
  warn "Log out and back in (or reboot), then re-run this script."
  exit 0
fi
ok "docker works without sudo"

step "Docker smoke test"
docker run --rm hello-world >/dev/null && ok "hello-world ran"

# --- 4. VS Code + Dev Containers extension ----------------------------------
step "VS Code Dev Containers extension"
if command -v code >/dev/null; then
  if code --list-extensions 2>/dev/null | grep -qi '^ms-vscode-remote.remote-containers$'; then
    ok "already installed"
  else
    code --install-extension ms-vscode-remote.remote-containers >/dev/null && ok "installed"
  fi
else
  warn "'code' not found. Install VS Code, then the 'Dev Containers' extension."
fi

# --- 5. Data directory (bags, RTAB-Map DBs; outside git) --------------------
step "Data directory"
mkdir -p "$DATA_DIR"
ok "$DATA_DIR (mounted at /data in the container)"

# --- 6. Pull pinned base image and build the dev image ----------------------
if [[ $DO_BUILD -eq 1 ]]; then
  step "Building $IMAGE_TAG"
  BASE_REF="$(awk '/^FROM /{print $2; exit}' "$SCRIPT_DIR/Dockerfile")"
  ok "base image (pinned): $BASE_REF"
  docker pull "$BASE_REF"
  # The image is built for this host's UID/GID so a plain `docker run` keeps
  # file ownership right. (VS Code builds its own copy and remaps the UID itself.)
  docker build \
    --build-arg USER_UID="$(id -u)" --build-arg USER_GID="$(id -g)" \
    -t "$IMAGE_TAG" "$SCRIPT_DIR"
  ok "built $IMAGE_TAG"
else
  step "Skipping image build (--no-build)"
fi

# --- 7. X11 access for container GUIs ---------------------------------------
# devcontainer.json's initializeCommand repeats this each time the container
# starts, because xhost grants are lost when you log out.
step "X11 access for RViz"
if [[ -n "${DISPLAY:-}" ]] && command -v xhost >/dev/null; then
  xhost +SI:localuser:"$(id -un)" >/dev/null && ok "granted to local user $(id -un)"
else
  warn "No DISPLAY or xhost here (headless/SSH?). GUIs will work after opening in VS Code."
fi

# --- 8. GPU device groups ----------------------------------------------------
# devcontainer.json passes the host's video/render GIDs via --group-add so the
# container user can open /dev/dri. render's GID varies between machines.
step "GPU device groups"
for grp in video render; do
  gid="$(getent group "$grp" | cut -d: -f3 || true)"
  if [[ -z "$gid" ]]; then
    warn "host has no '$grp' group"
  elif grep -q -- "--group-add=$gid\"" "$SCRIPT_DIR/devcontainer.json"; then
    ok "$grp GID $gid is in devcontainer.json"
  else
    warn "$grp GID here is $gid, but devcontainer.json doesn't add it."
    warn "Edit the --group-add lines in .devcontainer/devcontainer.json, or RViz will use software rendering."
  fi
done

step "Done"
cat <<EOF
    Next:
      1. code "$REPO_DIR"
      2. Ctrl+Shift+P -> "Dev Containers: Reopen in Container"
      3. In the container terminal:  ros2 run demo_nodes_cpp talker
EOF
