from openai import OpenAI

from config import BASE_URL, API_KEY, MODEL
from skills import skills_prompt
from tools import TOOL_SCHEMAS, TOOLS

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)

SYSTEM_PROMPT = f"""
You are a coding agent.
Your job is to code. Always code.

You have skills available. Each skill is a set of instructions for a task.
If a skill matches the user's request, call read_skill with its name and follow it.

{skills_prompt()}
"""


def call_llm(messages, tools=None):
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools or TOOL_SCHEMAS,
    )

    message = response.choices[0].message

    completion_details = response.usage.completion_tokens_details
    prompt_details = response.usage.prompt_tokens_details

    usage = {
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "reasoning_tokens": getattr(completion_details, "reasoning_tokens", None),
        "cached_tokens": getattr(prompt_details, "cached_tokens", None),
    }

    return message, usage


if __name__ == "__main__":
    user_input = input("Enter your prompt > ")
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_input},
    ]
    message, usage = call_llm(messages)
    print(f"\nAgent: {message.content}\n")
    print(f"Usage:\n {usage}")
