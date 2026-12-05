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