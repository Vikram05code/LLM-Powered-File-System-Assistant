"""
LLM-powered file-system assistant using Cohere tool/function calling.

The LLM is responsible for deciding which file-system tool to use.
The Python application is responsible for executing the actual tool.

Usage:
    python llm_file_assistant.py "Find resumes mentioning Python experience"

Environment variables:
    COHERE_API_KEY
    COHERE_MODEL (optional)
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any

import cohere
from dotenv import load_dotenv

from fs_tools import TOOL_FUNCTIONS


# Load variables from .env
load_dotenv()


SYSTEM_PROMPT = """
You are an LLM-powered file-system assistant.

You help users work with resume files stored in the local resumes directory.

Available operations:
- list files
- read PDF, TXT and DOCX files
- search inside files
- create/write text files

Rules:
1. Use the available tools instead of pretending you know file contents.
2. For "read all resumes", first list the resumes directory and then read the files.
3. For "find resumes mentioning X", list the resumes and search the appropriate files.
4. For a resume summary, read the requested resume first, summarize it, and then use
   write_file to create the summary.
5. Never claim that a file was created unless write_file returned success.
6. Keep final answers concise but useful.
"""


# ---------------------------------------------------------------------------
# Cohere tool definitions
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": (
                "Read a PDF, TXT, or DOCX file and return its extracted text "
                "and metadata."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Path to the file to read.",
                    }
                },
                "required": ["filepath"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": (
                "List files in a directory and return metadata such as "
                "name, extension, size and modified date."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "Directory path.",
                    },
                    "extension": {
                        "type": "string",
                        "description": (
                            "Optional file extension such as .pdf, .txt or .docx. "
                            "Use null when no filtering is required."
                        ),
                    },
                },
                "required": ["directory"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": (
                "Write text content to a file. Missing parent directories "
                "are automatically created."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Destination file path.",
                    },
                    "content": {
                        "type": "string",
                        "description": "Text content to write.",
                    },
                },
                "required": ["filepath", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_in_file",
            "description": (
                "Search a file case-insensitively for a keyword and return "
                "matching lines with surrounding context."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Path to the file.",
                    },
                    "keyword": {
                        "type": "string",
                        "description": "Keyword or phrase to search for.",
                    },
                },
                "required": ["filepath", "keyword"],
            },
        },
    },
]


def execute_tool(name: str, arguments: str) -> dict[str, Any]:
    """
    Execute a tool requested by Cohere.

    Cohere returns tool arguments as a JSON string.
    """

    try:
        parsed_arguments = json.loads(arguments)

        if name not in TOOL_FUNCTIONS:
            return {
                "success": False,
                "error": f"Unknown tool: {name}",
            }

        tool_function = TOOL_FUNCTIONS[name]

        print(f"\n[TOOL CALL]")
        print(f"Tool: {name}")
        print(f"Arguments: {json.dumps(parsed_arguments, indent=2)}")

        result = tool_function(**parsed_arguments)

        print("[TOOL RESULT]")
        print(json.dumps(result, indent=2, ensure_ascii=False)[:3000])

        return result

    except json.JSONDecodeError as exc:
        return {
            "success": False,
            "error": f"Invalid tool arguments: {exc}",
        }

    except Exception as exc:
        return {
            "success": False,
            "error": f"Tool execution failed: {type(exc).__name__}: {exc}",
        }


def get_text(response) -> str:
    """Extract the final text response from Cohere content items."""

    if not response.message.content:
        return ""

    text_parts = []

    for content_item in response.message.content:
        if getattr(content_item, "type", None) == "text":
            text = getattr(content_item, "text", None)

            if text:
                text_parts.append(text)

    return "\n".join(text_parts).strip()


def ask_assistant(user_query: str) -> str:
    """
    Send a user query to Cohere and execute tool calls until the model
    produces a final answer.
    """

    api_key = os.getenv("COHERE_API_KEY")

    if not api_key:
        raise RuntimeError(
            "COHERE_API_KEY is not configured. "
            "Add it to your .env file."
        )

    model = os.getenv(
        "COHERE_MODEL",
        "command-a-plus-05-2026",
    )

    client = cohere.ClientV2(api_key)

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        },
        {
            "role": "user",
            "content": user_query,
        },
    ]

    while True:

        response = client.chat(
            model=model,
            messages=messages,
            tools=TOOLS,
        )

        # ---------------------------------------------------------------
        # Model wants to call one or more tools
        # ---------------------------------------------------------------

        if response.message.tool_calls:

            # Add Cohere's assistant message to conversation history.
            messages.append(response.message)

            if response.message.tool_plan:
                print("\n[LLM TOOL PLAN]")
                print(response.message.tool_plan)

            # Execute every requested tool.
            for tool_call in response.message.tool_calls:

                tool_name = tool_call.function.name
                arguments = tool_call.function.arguments

                result = execute_tool(
                    tool_name,
                    arguments,
                )

                # Send tool result back to Cohere.
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(
                            result,
                            ensure_ascii=False,
                        ),
                    }
                )

            # Continue the loop.
            # Cohere can decide that another tool call is required.
            continue

        # ---------------------------------------------------------------
        # No tool call -> final answer
        # ---------------------------------------------------------------

        return get_text(response)


def main() -> None:

    query = " ".join(sys.argv[1:]).strip()

    if not query:
        query = input(
            "Ask the file assistant: "
        ).strip()

    if not query:
        print("Please provide a question.")
        return

    try:

        print("\nUSER:")
        print(query)

        print("\nASSISTANT:")

        answer = ask_assistant(query)

        print(answer)

    except Exception as exc:

        print(
            f"\nERROR: {type(exc).__name__}: {exc}"
        )


if __name__ == "__main__":
    main()