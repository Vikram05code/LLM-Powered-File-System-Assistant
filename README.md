# LLM-Powered File System Assistant

A Python-based LLM file-system assistant demonstrating:

- LLM tool/function calling
- Structured tool interfaces
- PDF, DOCX and TXT document parsing
- File system operations
- Multi-step tool execution
- Resume search and summarization

The project uses Cohere's Command model for LLM reasoning and tool selection.
The actual file-system operations are performed by deterministic Python tools.

## Project structure

```text
llm-file-system-assistant/
├── fs_tools.py
├── llm_file_assistant.py
├── requirements.txt
├── README.md
├── .gitignore
├── demo_commands.txt
├── resumes/
│   ├── resume_01_aarav.txt
│   ├── resume_02_priya.txt
│   ├── resume_03_rohan.txt
│   ├── resume_04_meera.txt
│   ├── resume_05_kabir.docx
│   ├── resume_06_ananya.docx
│   └── resume_07_rahul.pdf
├── output/
└── tests/
    └── test_fs_tools.py
```

## 1. Setup

Python 3.10+ is recommended.

```bash
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\activate
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## 2. Run the tests

```bash
pytest -q
```

The tests cover:
- TXT reading
- DOCX/PDF reading
- directory listing and extension filtering
- writing files
- case-insensitive search
- missing-file error handling

## 3. Configure the LLM

Set your COHERE API KEY.

PowerShell:

```powershell
$env:COHERE_API_KEY=" "
```

CMD:

```cmd
set COHERE_API_KEY=APIKEY
```

Optional model override:

```powershell
$env:COHERE_MODEL="command-a-plus-05-2026"
```

## 4. Run the assistant

From the project root:

```bash
python llm_file_assistant.py "Read all resumes in the resumes folder"
```

Other examples:

```bash
python llm_file_assistant.py "Find resumes mentioning Python experience"
```

```bash
python llm_file_assistant.py "Find resumes mentioning Java and summarize the matches"
```

```bash
python llm_file_assistant.py "Create a summary file for resumes/resume_01_aarav.txt"
```

For the summary request, the model can call `read_file` and then `write_file`. The generated file will normally be placed under `output/` when the request does not specify a destination.

## 5. How tool calling works

The architecture is:

```text
User
  |
  v
Cohere LLM
  |
  | Tool Call
  v
Python Tool Executor
  |
  +--> read_file()
  +--> list_files()
  +--> search_in_file()
  +--> write_file()
  |
  v
Local File System
  |
  v
Tool Result
  |
  v
Cohere LLM
  |
  v
Final Response
```

The model does not directly execute Python functions. It returns a structured function-call request such as:

```json
{
  "name": "search_in_file",
  "arguments": {
    "filepath": "resumes/resume_01_aarav.txt",
    "keyword": "Python"
  }
}
```

The application receives that request, executes the Python function, and sends the tool result back to the model. The model then produces the final answer.

## 6. Part A: Core tools

### `read_file`

```python
from fs_tools import read_file

result = read_file("resumes/resume_01_aarav.txt")
print(result)
```

Example response shape:

```json
{
  "success": true,
  "content": "...",
  "metadata": {
    "name": "resume_01_aarav.txt",
    "path": "resumes/resume_01_aarav.txt",
    "extension": ".txt",
    "size_bytes": 1234,
    "modified_date": "2026-08-09T09:00:00"
  },
  "character_count": 850
}
```

### `list_files`

```python
from fs_tools import list_files

print(list_files("resumes", ".pdf"))
```

### `write_file`

```python
from fs_tools import write_file

print(write_file("output/test.txt", "Hello from the file assistant."))
```

### `search_in_file`

```python
from fs_tools import search_in_file

print(search_in_file("resumes/resume_01_aarav.txt", "Python"))
```

The search result includes matching line numbers and the previous/current/next line where available.
