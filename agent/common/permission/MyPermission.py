import re

DENY_LIST = [
    "rm -rf /",
    "sudo",
    "shutdown",
    "reboot",
    "mkfs",
    "dd if=",
    "> /dev/sda",
]
def check_deny_list(command: str):
    for pattern in DENY_LIST:
        if pattern in command:
            return f"已拦截：'{pattern}' 在黑名单中"
    return None

# 闸门2：规则匹配
DESTRUCTIVE_COMMAND_WORD = re.compile(
    r"(?i)(?:^|[;&|()\n])\s*(?:rm|del)(?=\s|$|[;&|()])"
)
def contains_destructive_command(command: str) -> bool:
    return bool(DESTRUCTIVE_COMMAND_WORD.search(command))

PERMISSION_RULES = [
    {
        "tools": ["read_file", "write_file", "edit_file"],
        "check": lambda args: not (WORKDIR / args.get("path", "")).resolve().is_relative_to(WORKDIR),
        "message": "访问了工作区之外的路径",
    },
    {
        "tools": ["run_bash"],
        "check": lambda args: contains_destructive_command(args.get("command", "")) or any(
            kw in args.get("command", "") for kw in ["rm ", "> /etc/", "chmod 777"]
        ),
        "message": "潜在破坏性命令",
    },
]

def check_rules(tool_name: str, args: dict) -> str | None:
    for rule in PERMISSION_RULES:
        if tool_name in rule["tools"] and rule["check"](args):
            return rule["message"]
    return None

# 闸门3：用户审批

def ask_user(tool_name: str, args: dict, reason: str) -> str:
    print(f"\n\033[33m[权限] {reason}\033[0m")
    print(f"   工具：{tool_name}({args})")
    choice = input("   是否允许？[y/N] ").strip().lower()
    return "allow" if choice in ("y", "yes") else "deny"

def check_permission(tool) -> bool:
    tool_name = tool["name"]
    tool_args = tool["args"]

    if tool_name == 'run_bash':
        reason = check_deny_list(tool_args.get("command", ""))
        if reason:
            print(f"\n\033[31m[已阻止] {reason}\033[0m")
            return False
    reason = check_rules(tool_name, tool_args)
    if reason:
        decision = ask_user(tool_name,  tool_args, reason)
        if decision == "deny":
            return False
    return True