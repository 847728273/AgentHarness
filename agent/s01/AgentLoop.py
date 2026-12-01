from langchain_core.messages import ToolMessage

from agent.common.model.MyInitModel import initLLM
from agent.common.permission.MyPermission import check_permission
from agent.common.tools.MyTools import get_weather, run_bash, run_glob, run_edit, run_write, run_read


def AgentLoop(message :list) -> list:
    tools = [get_weather, run_bash, run_read, run_write, run_edit, run_glob]
    tool_map = {t.name: t for t in tools}  # 映射只建一次
    llm = initLLM()
    llm = llm.bind_tools(tools)
    while True:
        response = llm.invoke(message)
        message.append(response)
        if not response.tool_calls:
            return message
        for call in response.tool_calls:
            if not check_permission(call):
                message.append(ToolMessage(content="权限被拒绝。", tool_call_id=call["id"]))
                continue
            tool_result = tool_map[call["name"]].invoke(call["args"])
            tool_msg = ToolMessage(content=str(tool_result), tool_call_id=call["id"])
            message.append(tool_msg)
