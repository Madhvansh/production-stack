#!/bin/bash
# The project's own load test: the router in front of its four fake engines, 60 seconds.   router.sh TREE TEMP
# The fake engines import five classes from vLLM only to build their answers, so a stand-in of a few
# lines replaces that package.
cd "$1" || exit 1
temp=$2
export PYTHONUNBUFFERED=1
source .venv/bin/activate
uv pip install --quiet --python .venv/bin/python openai || exit 1
package="$temp/stand-in/vllm/entrypoints/openai/chat_completion"
mkdir -p "$package"
cat > "$package/protocol.py" <<'PYTHON'
from pydantic import BaseModel, ConfigDict


class Anything(BaseModel):
    model_config = ConfigDict(extra="allow")


class ChatCompletionRequest(Anything):
    max_tokens: int | None = None


ChatCompletionResponseStreamChoice = ChatCompletionStreamResponse = Anything
DeltaMessage = UsageInfo = Anything
PYTHON
for i in 1 2 3 4; do
  PYTHONPATH="$temp/stand-in" python src/tests/perftest/fake-openai-server.py \
    --port "900$i" --speed 500 > "$temp/engine$i.log" 2>&1 &
done
sleep 5
bash src/vllm_router/perf-test.sh 8000 > "$temp/router.log" 2>&1 &
if ! curl --silent --fail --retry 30 --retry-delay 1 --retry-all-errors --output /dev/null http://localhost:8000/health; then
  echo "the router gives no answer"
  tail -n 60 "$temp/router.log"
  exit 1
fi
timeout 60 python src/tests/perftest/request_generator.py --qps 10 --num-workers 32 > "$temp/load.log" 2>&1
count() { { grep -aoE "$1" "$2" || true; } | wc -l; }
errors=$(count 'ERROR|Traceback' "$temp/router.log")
[ "$errors" -gt 0 ] && { grep -anE -A12 'ERROR|Traceback' "$temp/router.log" | head -n 50; }
echo "RESULT $(count 'got a response of' "$temp/load.log") answered, $(count 'Error in (consumer thread|process)' "$temp/load.log") failed, $errors errors"
pkill -f 'perftest/fake-openai-server.py'
pkill -f 'vllm_router'
exit 0
