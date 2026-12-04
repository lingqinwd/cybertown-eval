#!/usr/bin/env bash
# Stable AUP session helper for CyberTown experiments.
#
# This script is intentionally phase-oriented.  Each command is idempotent,
# writes a small status file, and leaves long sampling in a detached process.
# It keeps model paths and API keys in the environment, never in source files.
set -Eeuo pipefail

REPO_DIR="${REPO_DIR:-$HOME/cybertown-eval-aup}"
MODEL_DIR="${MODEL_DIR:-$HOME/models/Qwen2.5-1.5B-Instruct}"
MODEL_PORT="${MODEL_PORT:-8001}"
STATUS_DIR="$REPO_DIR/experiments/aup_session"
LOG_DIR="$REPO_DIR/logs"
MODEL_PID_FILE="$STATUS_DIR/qwen.pid"
RUN_PID_FILE="$STATUS_DIR/matrix.pid"

mkdir -p "$STATUS_DIR" "$LOG_DIR" "$REPO_DIR/experiments"

now() { date -Is; }
status() { printf '%s\n' "$*"; }
fail() { status "[FAIL] $*" >&2; exit 1; }

write_status() {
    local phase="$1" result="$2" detail="${3:-}"
    cat > "$STATUS_DIR/status.json" <<EOF
{"at":"$(now)","phase":"$phase","result":"$result","detail":"$detail","repo":"$REPO_DIR","model_dir":"$MODEL_DIR","model_port":$MODEL_PORT}
EOF
}

model_pid() {
    [ -f "$MODEL_PID_FILE" ] && cat "$MODEL_PID_FILE" || true
}

model_running() {
    local pid
    pid="$(model_pid)"
    [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null
}

check_model() {
    [ -f "$MODEL_DIR/config.json" ] || fail "模型目录缺少 config.json: $MODEL_DIR"
    [ -f "$MODEL_DIR/model.safetensors" ] || fail "模型权重不存在: $MODEL_DIR/model.safetensors"
    curl -fsS --max-time 5 "http://127.0.0.1:$MODEL_PORT/v1/models" >/dev/null || return 1
}

start_model() {
    if check_model; then
        write_status model ready "already_running"
        status "[OK] Qwen service already ready on :$MODEL_PORT"
        return 0
    fi
    if model_running; then
        write_status model loading "pid=$(model_pid)"
        status "[WAIT] Qwen process exists, poll /v1/models separately"
        return 0
    fi
    [ -d "$MODEL_DIR" ] || fail "模型目录不存在: $MODEL_DIR"
    local log="$LOG_DIR/qwen_$(date +%Y%m%d_%H%M%S).log"
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SERVE_MODEL_ID="$MODEL_DIR" \
        nohup python3 "$REPO_DIR/serve_qwen.py" > "$log" 2>&1 &
    echo "$!" > "$MODEL_PID_FILE"
    write_status model loading "pid=$(cat "$MODEL_PID_FILE"),log=$log"
    status "[STARTED] Qwen pid=$(cat "$MODEL_PID_FILE")"
    status "[NEXT] poll: $0 check"
}

check() {
    [ -d "$REPO_DIR" ] || fail "项目目录不存在: $REPO_DIR"
    [ -f "$REPO_DIR/tools/run_matrix.py" ] || fail "缺少 tools/run_matrix.py"
    python3 - <<'PY'
import sys
try:
    import torch
    print(f"torch={torch.__version__} hip={torch.version.hip} gpu={torch.cuda.is_available()}")
except Exception as exc:
    print(f"torch_error={exc}")
PY
    if check_model; then
        write_status check ready "model_endpoint=ready"
        status "[OK] model endpoint ready"
    else
        write_status check waiting "model_endpoint=down"
        status "[WAIT] model endpoint is not ready"
        return 1
    fi
    if [ -n "${QDRANT_URL:-}" ]; then
        curl -fsS --max-time 5 "$QDRANT_URL/collections" >/dev/null \
            && status "[OK] Qdrant reachable" \
            || status "[WARN] Qdrant not reachable at configured QDRANT_URL"
    else
        status "[INFO] QDRANT_URL not set. Memory-on matrix will be refused by run_matrix.py."
    fi
}

run_matrix() {
    local name="$1" provider="$2" model_id="$3" base_url="$4" api_key="$5" profile="$6"
    shift 6
    local out="$REPO_DIR/experiments/${name}_$(date +%Y%m%d_%H%M%S).csv"
    check_model || fail "Qwen service is not ready"
    if [ -z "${QDRANT_URL:-}" ]; then
        fail "QDRANT_URL must be set for the memory-on arm"
    fi
    [ -f "$RUN_PID_FILE" ] && kill -0 "$(cat "$RUN_PID_FILE")" 2>/dev/null \
        && fail "another matrix is running: pid=$(cat "$RUN_PID_FILE")"
    local log="$LOG_DIR/${name}_$(date +%Y%m%d_%H%M%S).log"
    nohup env \
        python3 "$REPO_DIR/tools/run_matrix.py" \
        --repeats 12 --turns 6 --arms off,on \
        --out "$out" --model-profile "$profile" --provider "$provider" \
        --model-id "$model_id" --base-url "$base_url" --api-key "$api_key" \
        --qdrant-url "$QDRANT_URL" --collection "cybertown_${name}_$(date +%Y%m%d_%H%M%S)" \
        --ready-timeout 180 --turn-timeout 300 \
        "$@" > "$log" 2>&1 &
    echo "$!" > "$RUN_PID_FILE"
    write_status matrix running "pid=$(cat "$RUN_PID_FILE"),name=$name,out=$out,log=$log"
    status "[STARTED] matrix pid=$(cat "$RUN_PID_FILE")"
    status "[NEXT] check: $0 matrix-status"
}

matrix_status() {
    local pid="$( [ -f "$RUN_PID_FILE" ] && cat "$RUN_PID_FILE" || true )"
    if [ -z "$pid" ]; then
        status "[IDLE] no matrix pid file"
    elif kill -0 "$pid" 2>/dev/null; then
        status "[RUNNING] pid=$pid"
    else
        status "[DONE] pid=$pid"
        rm -f "$RUN_PID_FILE"
    fi
    [ -f "$STATUS_DIR/status.json" ] && cat "$STATUS_DIR/status.json"
    ls -1t "$LOG_DIR"/*matrix* "$REPO_DIR"/experiments/*.csv 2>/dev/null | head -8 || true
}

stop() {
    local pid
    pid="$(model_pid)"
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then kill "$pid" || true; fi
    rm -f "$MODEL_PID_FILE"
    write_status stop stopped "model_stopped"
    status "[OK] session helper stopped its model process"
}

case "${1:-check}" in
    check) check ;;
    start-model) start_model ;;
    matrix-status) matrix_status ;;
    run-local) run_matrix "aup_local_qwen15b" openai "$MODEL_DIR" "http://127.0.0.1:$MODEL_PORT/v1" "local" "aup_local_1p5b" --env EMBED_MODEL_TYPE=local ;;
    run-deepseek) [ -n "${DEEPSEEK_API_KEY:-}" ] || fail "DEEPSEEK_API_KEY is not set"; run_matrix "aup_deepseek" openai "deepseek-chat" "https://api.deepseek.com/v1" "$DEEPSEEK_API_KEY" "aup_deepseek" --env EMBED_MODEL_TYPE=local ;;
    stop) stop ;;
    *) fail "usage: $0 check|start-model|matrix-status|run-local|run-deepseek|stop" ;;
esac
