import os
import sys


def main():
    if len(sys.argv) > 1:
        target = sys.argv[1]
        if not os.path.isdir(target):
            sys.exit(f"Not a directory: {target}")
        os.chdir(target)

    from context import reminder
    from llm import SYSTEM_PROMPT, call_llm
    from todo import active_form
    from tools import execute
    from ui import ui

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    ui.banner()

    while True:
        user_input = ui.ask()
        if not user_input:
            break

        messages.append({"role": "user", "content": user_input})

        while True:
            injection = reminder()
            ui.injection(injection["content"])

            with ui.working(active_form()):
                message, usage = call_llm(messages + [injection])

            messages.append(message.model_dump(exclude_none=True))
            ui.usage(usage)

            if message.content:
                ui.agent(message.content)

            if not message.tool_calls:
                break

            for tool_call in message.tool_calls:
                args, result = execute(tool_call)
                ui.tool(tool_call.function.name, args, result)

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    }
                )

    ui.summary()


if __name__ == "__main__":
    main()
