import os
import subprocess
from pathlib import Path

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from agent.common.constant.MyConstant import WORKDIR


# ---------------------------------------------------------------------------
# 获取天气
# ---------------------------------------------------------------------------
class GetWeatherInput(BaseModel):
    """获取天气的输入参数。"""
    city: str = Field(
        description="城市名称"
    )


@tool(description="获取给定城市的天气", args_schema=GetWeatherInput)
def get_weather(city: str):
    return f"{city}的天气是26度"


# ---------------------------------------------------------------------------
# 执行控制台指令
# ---------------------------------------------------------------------------
class RunBashInput(BaseModel):
    """执行控制台指令的输入参数。"""
    command: str = Field(
        description="要执行的 shell 命令"
    )


@tool(description="执行控制台指令", args_schema=RunBashInput)
def run_bash(command: str):
    # 危险指令（子串匹配，避免 "sudo ls" 这类绕过）
    dangerous = ["rm -rf /", "sudo", "shutdown", "reboot", "> /dev/"]

    if any(d in command for d in dangerous):
        return "异常：当前指令是危险指令"

    r = subprocess.run(
        command,
        shell=True,
        cwd=WORKDIR,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=120,
    )
    out = (r.stdout + r.stderr).strip()
    return out


# ---------------------------------------------------------------------------
# 路径安全
# ---------------------------------------------------------------------------
def safe_path(p: str) -> Path:
    path = (WORKDIR / p).resolve()
    if not path.is_relative_to(WORKDIR):
        raise ValueError(f"路径越界 逃出了工作区: {p}")
    return path


# ---------------------------------------------------------------------------
# 读取文件
# ---------------------------------------------------------------------------
class RunRead(BaseModel):
    """读取文件内容的输入参数。"""
    path: str = Field(
        description="相对于工作区的文件路径"
    )
    limit: int | None = Field(
        default=None,
        description="最多读取的行数；不传则读取全部"
    )


@tool(description="读取文件内容", args_schema=RunRead)
def run_read(path: str, limit: int | None = None) -> str:
    try:
        lines = safe_path(path).read_text(encoding="utf-8").splitlines()
        if limit is not None and limit < len(lines):
            lines = lines[:limit] + [f"...（还有 {len(lines) - limit} 行未显示）"]
        return "\n".join(lines)
    except Exception as e:
        return f"错误：{e}"


# ---------------------------------------------------------------------------
# 写入文件
# ---------------------------------------------------------------------------
class RunWrite(BaseModel):
    """文件写入的输入参数。"""
    path: str = Field(
        description="相对于工作区的文件路径"
    )
    content: str = Field(
        description="写入内容"
    )


@tool(description="文件写入", args_schema=RunWrite)
def run_write(path: str, content: str) -> str:
    try:
        file_path = safe_path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        return f"已写入 {len(content)} 字节到 {path}"
    except Exception as e:
        return f"错误：{e}"


# ---------------------------------------------------------------------------
# 编辑文件
# ---------------------------------------------------------------------------
class RunEdit(BaseModel):
    """文件编辑的输入参数。"""
    path: str = Field(
        description="相对于工作区的文件路径"
    )
    old_text: str = Field(
        description="要替换的原文"
    )
    new_text: str = Field(
        description="替换后的新文本"
    )


@tool(description="文件编辑", args_schema=RunEdit)
def run_edit(path: str, old_text: str, new_text: str) -> str:
    try:
        file_path = safe_path(path)
        text = file_path.read_text(encoding="utf-8")
        if old_text not in text:
            return f"错误：在 {path} 中未找到要替换的文本"
        file_path.write_text(text.replace(old_text, new_text, 1), encoding="utf-8")
        return f"已编辑 {path}"
    except Exception as e:
        return f"错误：{e}"


# ---------------------------------------------------------------------------
# 文件查找
# ---------------------------------------------------------------------------
class RunGlobInput(BaseModel):
    """文件查找的输入参数。"""
    pattern: str = Field(
        description="glob 模式，例如 **/*.py 或 src/**/*.txt"
    )


@tool(description="按 glob 模式查找工作区文件", args_schema=RunGlobInput)
def run_glob(pattern: str) -> str:
    import glob as g
    try:
        matches = sorted({
            match for match in g.glob(pattern, root_dir=WORKDIR, recursive=True)
            if (WORKDIR / match).resolve().is_relative_to(WORKDIR)
        })
        shown = matches[:200]
        if len(matches) > 200:
            shown.append("...（匹配过多已省略，请缩小匹配模式）")
        return "\n".join(shown) if shown else "（无匹配）"
    except Exception as e:
        return f"错误：{e}"