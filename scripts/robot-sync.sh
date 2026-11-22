#!/usr/bin/env bash
# Copy data and reference files from the robot to this PC.
#
#   scripts/robot-sync.sh space            # robot disk space + bag folder size
#   scripts/robot-sync.sh bags [-n]        # robot ~/bags/ -> ~/Projects/a1/data/bags/
#   scripts/robot-sync.sh vendor [-n]      # Yahboom URDF/launch/config snapshot
#                                          #   -> ~/Projects/a1/vendor/yahboom-<date>/
#   scripts/robot-sync.sh all [-n]         # bags + vendor
#
#   -n   dry run (show what would be copied)
#
# Env overrides: ROBOT (ssh host, default "a1"), ROBOT_BAG_DIR (default "bags",
# relative to the robot's home).
#
# Nothing is ever deleted on the robot or locally. Re-running only copies what's
# new or changed, and partial transfers resume.

set -euo pipefail

ROBOT="${ROBOT:-a1}"
ROBOT_BAG_DIR="${ROBOT_BAG_DIR:-bags}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
A1_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"      # ~/Projects/a1
DATA_DIR="$A1_DIR/data/bags"
VENDOR_DIR="$A1_DIR/vendor/yahboom-$(date +%F)"
YWS='~/yahboomcar_ros2_ws'                     # expanded on the robot

usage() { sed -n '2,17p' "$0"; exit "${1:-0}"; }
step()  { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }

cmd="${1:-}"; shift || true
case "$cmd" in -h|--help|help) usage ;; esac
DRY=()
for a in "$@"; do
  case "$a" in -n|--dry-run) DRY=(--dry-run) ;; -h|--help) usage ;; *) usage 2 ;; esac
done
[[ -n "$cmd" ]] || usage 2

ssh -o ConnectTimeout=6 -o BatchMode=yes "$ROBOT" true 2>/dev/null \
  || { echo "Can't reach '$ROBOT' over SSH (robot off, or not on Wi-Fi?)." >&2; exit 1; }

space() {
  step "Robot disk space"
  # ~/bags is a link to /data/bags (separate data partition) on the robot; show both disks.
  ssh "$ROBOT" "df -h ~ ~/$ROBOT_BAG_DIR/ 2>/dev/null | awk 'NR==1||!seen[\$1]++'; du -shL ~/$ROBOT_BAG_DIR 2>/dev/null || echo '(no ~/$ROBOT_BAG_DIR yet)'"
}

bags() {
  step "Bags: $ROBOT:~/$ROBOT_BAG_DIR/ -> $DATA_DIR/"
  if ! ssh "$ROBOT" "test -d ~/$ROBOT_BAG_DIR"; then
    echo "  nothing to copy: ~/$ROBOT_BAG_DIR doesn't exist on the robot yet"
    return 0
  fi
  mkdir -p "$DATA_DIR"
  rsync -a --partial --info=progress2,stats1 "${DRY[@]}" \
    "$ROBOT:$ROBOT_BAG_DIR/" "$DATA_DIR/"
  [[ ${#DRY[@]} -gt 0 ]] || { echo; ls -1 "$DATA_DIR"; }
}

vendor() {
  step "Vendor snapshot -> $VENDOR_DIR/"
  mkdir -p "$VENDOR_DIR"
  # Source trees only (no build/install/log). Paths are on the robot.
  local srcs=(
    "$YWS/yahboomcar_ws/src/yahboomcar_description"
    "$YWS/yahboomcar_ws/src/yahboomcar_bringup"
    "$YWS/yahboomcar_ws/src/yahboomcar_base_node"
    "$YWS/yahboomcar_ws/src/yahboomcar_ctrl"
    "$YWS/yahboomcar_ws/src/yahboomcar_nav/launch"
    "$YWS/yahboomcar_ws/src/yahboomcar_nav/params"
    "$YWS/software/library_ws/src/robot_localization/launch"
    "$YWS/software/library_ws/src/robot_localization/params"
    "$YWS/software/library_ws/src/sllidar_ros2/launch"
    "$YWS/software/library_ws/src/ascamera/launch"
    "$YWS/software/library_ws/src/ascamera/configurationfiles"
  )
  for s in "${srcs[@]}"; do
    # keep the path below the workspace root, e.g. yahboomcar_ws/src/yahboomcar_bringup
    local rel="${s#"$YWS"/}"
    if ssh "$ROBOT" "test -e $s"; then
      mkdir -p "$VENDOR_DIR/$(dirname "$rel")"
      rsync -a "${DRY[@]}" --exclude build/ --exclude install/ --exclude log/ \
        "$ROBOT:$s" "$VENDOR_DIR/$(dirname "$rel")/"
      echo "  ok   $rel"
    else
      echo "  skip $rel (not on robot)"
    fi
  done
  if [[ ${#DRY[@]} -eq 0 ]]; then
    # Environment and package versions the bags depend on.
    ssh "$ROBOT" "grep -E '^(export|source)' ~/.bashrc" > "$VENDOR_DIR/robot-bashrc-env.txt"
    ssh "$ROBOT" "dpkg-query -W -f='\${Package} \${Version}\n' 'ros-humble-*' 2>/dev/null" \
      > "$VENDOR_DIR/robot-ros-packages.txt"
    ssh "$ROBOT" "head -1 /etc/nv_tegra_release; . /etc/os-release; echo \$PRETTY_NAME" \
      > "$VENDOR_DIR/robot-system.txt"
    echo "  ok   robot-bashrc-env.txt, robot-ros-packages.txt, robot-system.txt"
    du -sh "$VENDOR_DIR"
  fi
}

case "$cmd" in
  space)  space ;;
  bags)   space; bags ;;
  vendor) vendor ;;
  all)    space; bags; vendor ;;
  *)      usage 2 ;;
esac
