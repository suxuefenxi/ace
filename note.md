ace.py：agent的编排框架
online有个windows大小：online_eval_frequency 既是窗口大小，也决定了多久触发一次测试与训练循环。

if step % curator_frequency == 0: curator改playbook是有间隔的，而且带有bulletpoint analyzer，注意看config里面他是多少

---

ace_batch.py的重要函数_train_batch很复杂，还没理解。他是并行的

curator的prompt我感觉这部分是不是有点多余，建议做实验看看去掉后有没有影响：
**Training Context:**
- Total token budget: {token_budget} tokens
- Training progress: Sample {current_step} out of {total_samples}

---

CURATOR_OPERATIONS_AGGREGATION_PROMPT负责ace_batch里面分组curator后做组合，真正的动playbook

---

关于并行batch的具体做法:

Optimized tool selection不是的——**组内不是每个样本单独做 Curator，而是把整个组的反思拼成一份材料，一次 Curator 调用产出该组的 proposal**。然后再把所有组的 proposal 打包交给 reducer。

## 例子

假设 batch 有 12 个样本（样本 1–12），`curator_num_groups` 未配置，默认 $\lfloor\sqrt{12}\rfloor = 3$ 组，每组 4 条反思：

```text
Phase 1: 12 个样本并行 Generator + Reflector
         → 得到 12 份反思 R1, R2, ..., R12

Phase 2 分组:
  组1 = {R1, R2, R3, R4}
  组2 = {R5, R6, R7, R8}
  组3 = {R9, R10, R11, R12}
```

**每组一次 Curator 调用（3 次并行）**。组 1 的输入是把 4 条反思拼起来：

```text
[Sample 1] R1 的反思内容
---
[Sample 2] R2 的反思内容
---
[Sample 3] R3 的反思内容
---
[Sample 4] R4 的反思内容
```

外加当前的 playbook 和拼接的 context。Curator 看完这 4 条反思，返回该组的 ADD 提案，比如：

```json
组1 proposal: [
  {ADD, formulas_and_calculations, "使用 X 公式而非 Y"},
  {ADD, common_mistakes, "注意单位换算 A→B"}
]
组2 proposal: [
  {ADD, formulas_and_calculations, "计算 X 时应使用公式 X"}   ← 和组1重复
]
组3 proposal: [
  {ADD, strategies, "先识别题型再选方法"}
]
```

**Reducer（1 次调用）**。把三个组的 proposal 全部打包，连同当前 playbook 一起交给 `aggregate_operations`，它去重合并：

```text
输入: 组1的2条 + 组2的1条(重复) + 组3的1条
输出:
  {ADD, formulas_and_calculations, "使用 X 公式而非 Y"}   ← 合并组1、组2
  {ADD, common_mistakes, "注意单位换算 A→B"}
  {ADD, strategies, "先识别题型再选方法"}
```

**Apply 一次**。最终 3 条 ADD 一次性写入 playbook，本 batch 的 Curator 部分结束，进入 Phase 3 的并行重新生成。

总结调用次数：3 次组级 proposal + 1 次 reducer = 4 次 Curator LLM 调用，而不是 12 次（每样本一次）。组的存在就是为了把“每样本一次”压缩成“每组一次”，并行执行后再统一去重。

bullet合并后的helpful，harmful怎么计数，代码是让LLM累加起来total，感觉没有校验，而且数量骤增

---

bulletpoint analyzer用sentence transformers做向量相似度，可以选择去除冗余（相似的取一条其他删除），或者调用LLM来merge

---

用模型**claude-haiku-5-5**，gemini-3.5-flash-lite，**gemma-4-26b-a4b**，claude关闭思考得额外写

---

# 一些有价值的通用缺陷和改进
1. Reflector：从“事后归因”升级为“可判定的前置条件（When-Then）”

Reflector总结给 Curator 的 key_insight 往往是无判定条件的软提示（例如“注意区分小数还是百分比”、“注意检查期初还是期末现金流”、“注意保持浮点精度”）。

强制结构化经验格式：要求 Reflector 输出的经验必须包含明确的 Condition (触发特征) → Action (执行规则) → Exclusion (反例/不适用场景)，禁止输出“be mindful / verify whether / pay attention to”这类不可执行的空泛建议。

2. Curator：打破“只增不改（Append-Only）”，引入冲突消解与回归门控

本次 500 步里 Curator 做了 116 次 ADD，没有一次针对旧规则的改写或淘汰。同一主题（如 PPP、利率、毛利率、NPV）不断堆砌新规则，导致新旧规则并存、边界模糊，甚至把原本做对的题带偏

通用改进：
a. 强约束 UPDATE / MERGE 优先于 ADD：在 Curator 写入前，先做主题检索/相似度匹配。如果 Playbook 中已有同主题规则，强制要求合并或细化边界（例如把“单利”和“复利”写进同一条规则的条件分支里），而不是另起一条新 bullet。

b. 利用 post_curate 做“闭环验证与自动回滚（Post-Curate Gating）”：
当前框架其实已经执行了 post_curate，但只记录结果、不参与决策。完全可以把它变成写入门控：
如果原本做对（pre_train 对），Curator 更新后 post_curate 反而做错 
→
→ 立即回滚本次 Curator 操作，或将触发退化的相关 bullet 标记 harmful +1；
如果原本做错、post_reflect 改对，但 post_curate 依然做错 
→
→ 说明刚刚新增的经验在无提示下不可用，应拒绝直接入库，或退回给 Reflector 重新提炼更明确的触发条件。

c. 建立真正的淘汰机制：当一条 bullet 的 harmful 占比超过阈值或长期被引用却未带来增益时，自动降权或移出 Playbook，防止历史包袱越滚越大。

3. Generator：从“全量 Playbook 注入”改为“按需检索 + 少而精”

模型在 post_curate 时经常同时勾选 3–5 条主题相近但前提不同的规则（例如 Step 463 同时引用了 5 条 PPP 规则），互相干扰导致推理崩溃。

通用改进：
引入轻量检索（Top-K Retrieval）：在 Generator 推理前，先根据当前问题检索最相关的 Top-K（如 5–8 条）Playbook bullets，而不是全量注入。这能同时降低上下文噪声、减少规则误触和 Token 成本。

限制单步引用数与冲突提示：在 Generator Prompt 中明确要求只选取直接匹配当前题设条件的规则，避免“相关性弱但字面相似”的规则混入推理链。

4. 系统层面：给推理闭环补齐“确定性执行器” (CoT -> ReAct)

将**“方法选择（Playbook 负责）”与“精确执行（Tool/Code 负责）”解耦。对需要精确算术、逻辑验证、或代码执行的任务，给 Generator 配备对应工具（如计算器 / Python 沙盒），让 Reflector 和 Curator 专注于策略与公式边界**，不再用大量无效的“注意计算精度”文本去污染 Playbook。

---

我有一个思考，就是curator提出add的bullet，正常情况我们是期望他至少是对现在这道题有用，比如post时使用了他能做对

如果只看 pre_train 做错、最需要新经验来修复的 69 道题：

用了新 bullet 且修对：15 题（21.7%）
用了新 bullet 但依然做错：26 题（37.7%）
没用新 bullet 且依然做错：25 题（36.2%）
没用新 bullet 却偶然做对：3 题（4.3%）

使用了当前新增 bullet，但 post_curate 依然做错（28 题，其中 26 题本来就错、2 题从对变错）

有些是心算错导致

核心结论
当前 Curator 的 ADD 即时有效率很低：在最需要修复的 69 道错题中，新增的 bullet 只有 21.7%（15/69） 真正在 post_curate 时被用上且修对了当前题；高达 73.9%（51/69） 要么被 Generator 忽略（36.2%），要么即使用了也依然做错（37.7%）。

这直接印证了前文提到的“Post-Curate 门控”价值：如果在每次 Curator 修改完 Playbook 后，把 post_curate 当作单元测试——只有当新经验在 post_curate 确实被引用且把当前题修对（或至少不让原本对的题退化）时才允许提交入库，就能从源头上挡掉这 70%+ 的无效或冗余 ADD，让 Playbook 保持精简、高信噪比。

所以审核经验有必要，可以再跑一下，然后判断，也有的是generator没有检索到

---

有个关键的功能没有用，bullet analyzer,应该启用它训练，看看是否有去冗余，合并，然后还有没有很多bullet没被用过。

---

使用llama运行qwen 3.5 9b

/data/lizhongxian/llama.cpp/build/bin/llama-server \
  -m /data/lizhongxian/models/Qwen3.5-9B-Q4_K_M.gguf \
  -c 8192 \
  -ngl 99 \
  --device CUDA1 \
  --split-mode none \
  --host 127.0.0.1 \
  --port 8080 \
  -fa on