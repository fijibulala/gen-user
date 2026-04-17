---
name: gen-user
description: 生成 Zeelool 测试用户（V0/V1/V2/V3 会员级别 × US/PR/CA/GB 地址国家）。通过调用测试环境 API 完成注册、地址、下单、支付全流程。
allowed-tools: Bash, AskUserQuestion
---

# gen-user — Zeelool 测试用户生成器

## 触发方式

```
/gen-user                    # 交互模式
/gen-user v1                 # V1 会员，默认 US 地址
/gen-user v1 gb              # V1 会员，英国地址
/gen-user v2 ca 3            # 生成 3 个 V2 会员，加拿大地址
/gen-user v0 pr 5            # 生成 5 个 V0 会员，波多黎各地址
```

## 会员级别 × 地址国家

| 级别 | 购买数量 | 流程 |
|------|----------|------|
| V0 | — | 注册 → 添加地址 |
| V1 | qty=1 | 注册 → 地址 → 查SKU → 加购 → 下单 → 支付 |
| V2 | qty=2 | 同 V1 |
| V3 | qty=4 | 同 V1 |

| 国家代码 | 国家 |
|----------|------|
| us | United States（默认） |
| pr | Puerto Rico |
| ca | Canada |
| gb | United Kingdom |

## 执行步骤

### 1. 解析参数

从用户输入的 args 中解析：
- **级别**：v0 / v1 / v2 / v3（不区分大小写，缺省询问）
- **国家**：us / pr / ca / gb（不区分大小写，缺省默认 us）
- **数量**：正整数，默认 1，最大 20（缺省默认 1）

如果级别缺失，使用 AskUserQuestion 询问；国家和数量缺失直接用默认值。

### 2. 确认执行

展示即将执行的操作摘要：

```
即将生成：
  级别：V{N}
  国家：{COUNTRY}
  数量：{count} 个
  脚本：~/.claude/skills/gen-user/scripts/gen_member.py
  环境：https://test-api-zeelool.xmslol.cn
```

数量 > 5 时**必须** AskUserQuestion 二次确认。

### 3. 执行脚本

对每一个用户依次执行：

```bash
python /c/Users/XMS/.claude/skills/gen-user/scripts/gen_member.py {level} {country} 2>&1
```

- 每次执行后打印该条结果
- 失败（非零退出码 或输出含 `失败:` / `AssertionError`）时**不中断**，记录原因继续下一条

### 4. 输出结果汇总

```
结论：成功 {ok} / 失败 {fail} / 共 {total}

成功：
  #1  V1-GB  email=xxx@example.com  order_no=ZL20240001
  #2  V1-GB  email=yyy@example.com  order_no=ZL20240002

失败（若有）：
  #3  原因：注册失败: {...}
```

- V0 无订单号，输出 email 即可
- V1/V2/V3 从 `[完成]` 行提取 email 和 order_no

## 错误处理

| 错误场景 | 处理方式 |
|----------|----------|
| Python 未安装 | 提示安装 Python 3 |
| 缺少依赖 | 提示运行 `pip install faker requests urllib3` |
| 国家代码无效 | 提示可选值：us / pr / ca / gb |
| 注册接口异常 | 报告响应体 |
| 支付失败 | 报告 status 和响应体 |

## 注意事项

- 仅限 Test 环境（`test-api-zeelool.xmslol.cn`），**禁止在 Prod 执行**
- SKU 固定为 `ZJGP862052-01`，如需更换修改 `scripts/gen_member.py` 的 `SKU` 变量
- 新增国家：在 `scripts/gen_member.py` 的 `ADDRESS_PAYLOADS` 字典中添加即可
- 单次最多生成 20 个
