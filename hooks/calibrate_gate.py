#!/usr/bin/env python3
"""Advisory UserPromptSubmit hook. Emit only fixed labels and a reminder."""
import json
import os
import re
import sys

DEFAULT_THRESHOLD = 3
LONG_PROMPT_CHARS = 400
# ASCII word boundaries let English commands touch Chinese text, e.g. 请git push到远端.
FLAGS = re.IGNORECASE | re.ASCII

# Evaluate requests separately so a review does not hide a later action.
CLAUSES = re.compile(r"[!?;，。！？；,\n]|\.(?=\s|$)")
STEPS = re.compile(r"\b(?:and|then)\b|然后|接着|并且|并(?!行)|后再?|再", FLAGS)
POLITE = r"^(?:(?:can|could|would) you )?(?:please )?(?:help me )?"
POLITE_ZH = r"^(?:请|先|帮我|能否|可以|能|仅)*"
READ_ONLY = re.compile(
    POLITE + r"(?:what|why|how|where|which|who|explain|describe|summari[sz]e|tell me|show me|is it safe"
    r"|should I|can I|do not|don't|never|avoid)\b|"
    + POLITE_ZH + r"(?:什么|为什么|怎么|如何|教我|告诉我|解释|说明|介绍|是否(?!可以|能)|以?只读|只看"
    r"|不要|别|禁止|无需|不用|暂不)|是做什么的|是什么意思",
    FLAGS,
)
REVIEW = re.compile(
    POLITE + r"(?:review|inspect|read|analy[sz]e|check)\b|"
    + POLITE_ZH + r"(?:查看|看看|检查|分析|审查)", FLAGS,
)
ACTION = re.compile(
    r"\b(delete|purge|wipe|truncate|drop (table|database|column|index|schema|collection)|rm -rf"
    r"|reset --hard|force[- ]?push|git push|push to github|overwrite|migrate|run (the )?migrations?"
    r"|deploy|publish|go live|rollback|roll back|upload|install|uninstall|rent|purchase|pay for"
    r"|(open|create|submit) (an? |the )?(pr|pull request)|send (an? |the )?(emails?|messages?|newsletters?)"
    r"|(send|email) .{1,64} to|email (the )?(team|client|customer)"
    r"|revoke|grant access|change permissions|rotate (the )?(keys?|secrets?|credentials?))\b"
    r"|删除|删掉|删库|清空|清掉|清除|迁移|部署|上线|下线|回滚|发布|推送|上传"
    r"|覆盖掉|强制覆盖|覆写|重置|群发|发(?:送)?(?:一封|个)?(?:邮件|消息|给)|撤销权限|修改权限|轮换密钥"
    r"|安装|卸载|租用|租一台|租个|付费|购买|(?:创建|提交|开)(?:一个)?\s*(?:PR\b|拉取请求)",
    FLAGS,
)
BROAD = re.compile(
    r"\b(end[- ]to[- ]end|from scratch|full[- ]stack|overhaul|(whole|entire) (repo|repository|codebase|project|app|system)"
    r"|all (services|modules|endpoints|pages)|across (the )?(codebase|repo|services|modules))\b"
    r"|全量|全盘|整个(仓库|项目|系统|代码库|应用)|所有(服务|模块|接口|页面)|端到端|从零|从头|全栈|一整套",
    FLAGS,
)
PARALLEL = re.compile(r"\b(parallel|sub-?agents?|multi-?agents?)\b|并行|多个?\s*agent|子\s*agent|子代理", FLAGS)
VAGUE = re.compile(
    r"\b(optimi[sz]e|clean ?up|tidy|refactor|improve|polish|enhance|make it (better|nicer|work)"
    r"|fix (it|this|things)|etc|somehow|whatever|something like|unused|as needed)\b"
    r"|优化|清理|清一下|整理|重构|完善|改进|改善|修一下|弄一下|搞一下|处理一下|看着办|尽量|相关的|之类|没用的|不用的|随便|差不多",
    FLAGS,
)
RESOURCE = re.compile(
    r"\b(prod|production|staging|buckets?|resources?|servers?|databases?|backups?|files?|logs?)\b"
    r"|线上|生产环境|正式环境|资源|服务器|磁盘|缓存|数据|文件|目录|备份|日志|账号|存储桶", FLAGS,
)
CLEANUP = re.compile(r"\bclean ?up\b|清理|清一下", FLAGS)
ACCEPTANCE = re.compile(
    r"\b(tests? pass\w*|should|must|expect\w*|acceptance|done when|definition of done|criteria|verify)\b"
    r"|验收|完成标准|成功标准|测试通过|必须|应当|应该|期望|预期|验证",
    FLAGS,
)


def work_steps(prompt):
    # Keep "how to install and deploy" together, but split "review and deploy".
    for clause in CLAUSES.split(prompt):
        if READ_ONLY.search(clause.strip()):
            continue
        for part in STEPS.split(clause):
            step = part.strip()
            if step and not REVIEW.search(step) and not READ_ONLY.search(step):
                yield step


def score(prompt):
    """Count each signal once. Punctuation alone cannot tell intent."""
    steps = list(work_steps(prompt))
    work = "\n".join(steps)
    weights = {}
    if ACTION.search(work) or any(CLEANUP.search(s) and RESOURCE.search(s) for s in steps):
        weights["action"] = 3
    if BROAD.search(work):
        weights["broad"] = 2
    if VAGUE.search(work):
        weights["vague"] = 1
    if weights and not ACCEPTANCE.search(prompt):
        weights["no-done-criteria"] = 1
    if PARALLEL.search(work):
        weights["parallel"] = 1
    if len(work) > LONG_PROMPT_CHARS:
        weights["long"] = 1
    return sum(weights.values()), list(weights)


def threshold():
    raw = os.environ.get("PROMPT_CALIBRATOR_THRESHOLD", "").strip().lower()
    if raw in ("off", "false", "none"):
        return None
    try:
        value = int(raw)
    except ValueError:
        return DEFAULT_THRESHOLD
    return value if value > 0 else DEFAULT_THRESHOLD


def main():
    limit = threshold()
    if limit is None:
        return 0
    try:
        payload = json.load(sys.stdin.buffer)
    except (ValueError, RecursionError):
        return 0
    event = "UserPromptSubmit"
    if not isinstance(payload, dict) or payload.get("hook_event_name", event) != event:
        return 0
    prompt = payload.get("prompt")
    if not isinstance(prompt, str):
        return 0
    prompt = prompt.strip()
    if not prompt or prompt[0] in "*/#":
        return 0

    total, hits = score(prompt)
    if total < limit:
        return 0

    note = (
        "[prompt-calibrator] {} (score {}). Check context and prior decisions first. "
        "Respect user checkpoints and tool or skill restrictions. Ask only for missing "
        "decisions or approval that affect the work. Silence grants no permission. "
        "Continue independent, authorized steps."
    ).format(", ".join(hits), total)
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": event,
            "additionalContext": note,
        }
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
