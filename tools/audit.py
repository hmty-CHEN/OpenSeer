"""检查即将提交的 Git 索引。仅输出路径和问题类型，不回显匹配内容。"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOW = re.compile(
    r"\.gitignore|LICENSE|NOTICE|SOURCES\.md|README\.md|MODEL_CARD\.md|ASSET_AUDIT\.md|requirements\.txt"
    r"|docs/(?:training|engine|references|decision|license-zh|shenliu)\.md|engine/(?:VERSION|build\.sh|check\.sh)"
    r"|engine/src/\w+\.(?:cpp|h|inc)|engine/(?:python/seer_env|examples|tests)/\w+\.py"
    r"|training/(?:\w+\.py|tests/test_\w+\.py|config\.json|launch\.sh)"
    r"|data/meta/pvp_pools\.json"
    r"|training/data/(?:cores|tier|hidden_counters|fx_sort|pp_shift)\.json"
    r"|tools/(?:(?:audit|build_db|build_priority|gen_engine_data|gen_gear_data|gen_meta|shenliu|soul_ir)\.py|prepare\.sh)"
)
RULES = {
    "本地路径": r"/(?:home|Users|mnt|root|workspace|tmp)/|[A-Z]:[\\/]{1,2}Users[\\/]|/data/(?:tmp|dataproject)/",
    "网络地址": r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])|[\w.+-]+@[\w.-]+\.[a-z]{2,}",
    "凭据": r"-----BEGIN [\w ]*PRIVATE KEY|(?:gh[pousr]_|github_pat_|sk-)[\w-]{16,}|(?:password|api[_-]?key|access[_-]?token|authorization|cookie)\s*[:=]\s*['\"]?\S{6,}",
    "会话记录": r'"(?:session_id|conversation_id|native_message_id|content_sha256)"\s*:|["\x27]role["\x27]\s*:\s*["\x27](?:user|assistant|system)|<\|im_start\|>|\b(?:claude|codex|chatgpt)\b',
    "外部接口": r"\b(?:bridge|pcap|winpcap|scapy|mitmproxy|tcpdump|frpc|tshark)\b|抓包|桥接|米米号|登录状态",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def main():
    issues = []
    entries = git("ls-files", "-s", "-z").split(b"\0")[:-1]
    if not entries:
        sys.exit("索引为空")
    for record in entries:
        fields, raw = record.split(b"\t", 1)
        mode, sha, stage = fields.decode().split()
        path = raw.decode()
        if mode not in ("100644", "100755") or stage != "0" or not ALLOW.fullmatch(path):
            issues.append((path, "非白名单文件或文件模式"))
            continue
        blob = git("cat-file", "blob", sha)
        if b"\0" in blob or len(blob) > 512 * 1024:
            issues.append((path, "二进制或超大文件"))
            continue
        text = blob.decode("utf-8")
        if path == "tools/audit.py":
            text = text.split("RULES = {", 1)[0] + text.split("def git(", 1)[-1]
        for name, pattern in RULES.items():
            if re.search(pattern, path + "\n" + text, re.I):
                issues.append((path, name))
    for path, issue in issues:
        print(f"{issue}  {path}")
    if issues:
        sys.exit(1)
    print(f"通过，共 {len(entries)} 个索引文件")


if __name__ == "__main__":
    main()
