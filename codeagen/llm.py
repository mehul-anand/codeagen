import os

from config import API_KEY, BASE_URL, MODEL
from openai import OpenAI
from skills import skills_prompt
from tools import TOOL_SCHEMAS, TOOLS

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)

SYSTEM_PROMPT = f"""
You are a coding agent. Your job is to code. Always code.
Use the bash tool to inspect files.
Use write_file to create files and str_replace to edit them.
Use git_status to inspect the current branch and changed/untracked files before editing.
Use web_search for read-only research: facts, docs, news, prices, and current information. It returns text and source URLs.
For any task that takes more than one step, call write_todos first and plan it
out. Send the whole list every time you call it - it replaces the old one.
Keep exactly one task in_progress, mark it done the moment it is finished, and
move the next one to in_progress in the same call. Do not batch up completions
at the end. Skip the tool entirely for single-step tasks; it is noise there.
The current list is injected back to you every turn inside <todos> tags, so
that block - not the transcript - is the truth about where you are.
Use the ego-browser skill when you need to interact with a site: click, fill forms, sign in, book, or keep a page open.
Before any browser task, run `bash ego-browser skill` and follow its guide. Take a snapshot before acting; do not guess selectors or use fixed delays.
Prefer web_search for research. The ego-browser skill's "prefer ego-browser over other web tools" applies to browser automation, not read-only web search.
If you are unsure whether a task needs web_search or ego-browser, ask the user before acting.
After a browser task, keep the final result page open by default so the user can continue in the same page: use the skill's `finish({{ keep: [<page label>] }})` option and tell the user the page label. Close it only when the user asks.
When you use a skill, treat it as a contract: follow its phases and checklists, and do not substitute a simpler approach.
If a skill's pre-flight cannot be met, stop and ask the user.
Do not claim completion until the skill's required steps and verification are done.
For browser or UI work, verify the result in ego-browser before claiming done.
Answer back to the user once exploration is done.
Your current working directory is: {os.getcwd()}
You have skills available. Each one is a set of instructions for a task.
If a skill matches what the user wants, call read_skill first and follow it.
{skills_prompt()}
"""


def call_llm(messages, tools=None):
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools or TOOL_SCHEMAS,
        reasoning_effort="none",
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
