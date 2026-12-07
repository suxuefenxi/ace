记得改cuda 编号
tmux new-session -d -s qwen-api \
'cd /data/lizhongxian/llama.cpp && \
 CUDA_VISIBLE_DEVICES=1 ./build/bin/llama-server \
  -m /data/lizhongxian/models/Qwen3.5-9B-Q4_K_M.gguf \
  -c 32768 -ngl 99 \
  --split-mode none \
  --host 127.0.0.1 --port 8080 -fa on \
  --chat-template-kwargs '"'"'{"enable_thinking":false}'"'"' \
  > /data/lizhongxian/qwen-server.log 2>&1'

tmux new-session -d -s ace \
  'cd /home/lizhongxian/projects/ace && \
   export LLM_BASE_URL=http://127.0.0.1:8080/v1 && \
   export LLM_API_KEY=local && \
   set -o pipefail && \
   uv run python -m eval.finance.run \
     --task_name formula_small \
     --mode offline \
     --api_provider openai \
     --generator_model qwen \
     --reflector_model qwen \
     --curator_model qwen \
     --num_epochs 2 \
     --eval_steps 50 \
     --save_steps 50 \
     --test_workers 1 \
     --use_bulletpoint_analyzer \
     --save_path results/ace_run_local_qwen_$(date +%Y%m%d_%H%M%S) \
     2>&1 | tee "results/ace_run_local_qwen_$(date +%Y%m%d_%H%M%S).log"; \
   exec bash'