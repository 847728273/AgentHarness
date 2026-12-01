from langchain_core.messages import HumanMessage

from agent.s01.AgentLoop import AgentLoop

if __name__ == '__main__':
    message = []
    while True:
        query = input("\001\033[36m\002s01 >> \001\033[0m\002")
        if not query.strip():
            continue
        if query.strip().lower() in ("q", "quit"):
            break
        message.append(HumanMessage(query))
        message = AgentLoop(message)
        print(message[-1])



