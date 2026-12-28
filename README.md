MiniDev Autonomous

An autonomous AI-powered development assistant that can inspect, create, modify, organize, and delete files within a user-authorized workspace.

MiniDev Autonomous is a lightweight local development assistant built with Python, FastAPI, and Google Gemini. It receives development tasks, inspects the selected workspace, plans changes, performs controlled filesystem operations, and reviews its own modifications.

The agent can attempt to correct problems identified during review, repeating the process until the task is approved or an execution limit is reached.

The project explores how AI agents can assist with practical software development while maintaining explicit workspace boundaries and controlled filesystem access.

Features

* Autonomous execution: plans and performs multi-step development tasks.
* Workspace inspection: explores existing files and directory structures.
* File management: creates, reads, edits, deletes, and renames files and directories.
* Self-review: evaluates workspace changes using an independent review step.
* Automatic correction: attempts to fix problems identified during review.
* Execution tracking: displays the current agent stage, completed operations, and review results.
* Execution reporting: provides a summary of operations and the final execution status.
* Workspace isolation: restricts filesystem operations to the directory explicitly selected by the user.
* Controlled tool execution: Gemini interacts with the filesystem through predefined backend functions.
* Lightweight architecture: no database, Docker, or frontend frameworks.

Tech Stack

Technology	Purpose
Python 3.12+	Core application
FastAPI	Backend and API
Google Gemini API	AI reasoning, planning, and tool selection
Google Gen AI SDK	Gemini integration and function calling
HTML5	Web interface
CSS3	Interface styling
JavaScript	Frontend interactions

How It Works

MiniDev follows an autonomous execution cycle:

1. Receive: the user describes a development task.
2. Inspect: the agent analyzes the authorized workspace.
3. Plan: Gemini determines the necessary changes.
4. Execute: the backend performs filesystem operations through controlled tools.
5. Review: an independent Gemini review evaluates the resulting workspace.
6. Correct: if relevant problems are identified, the agent attempts additional modifications.
7. Report: the user receives the final status, operation history, and review summary.

The execution process is controlled by configurable limits:

* Maximum agent turns.
* Maximum filesystem operations.
* Maximum review and correction cycles.
* Maximum file size.
* Maximum review context.

The process stops when the task is completed, an execution limit is reached, or an unrecoverable error occurs.

Security

MiniDev follows a restricted workspace permission model.

* Filesystem operations are restricted to the selected workspace.
* Absolute paths and path traversal attempts are rejected.
* Existing symbolic links are rejected during path validation.
* The application’s own directory cannot be selected as a workspace.
* Filesystem operations are validated by the backend.
* Gemini does not receive unrestricted filesystem access.
* File operations are exposed through predefined tools.
* Execution limits help prevent uncontrolled agent loops and excessive API usage.
* The application is configured to listen on the local loopback interface.

Important security limitations:

MiniDev does not execute arbitrary shell commands, terminal commands, or external programs in its initial version. Its autonomy is limited to controlled filesystem operations.

Path validation reduces filesystem traversal risks but does not eliminate every possible race condition involving concurrent filesystem changes or symbolic links.

The application is intended for local use and should not be exposed to untrusted networks.

Project Structure

MiniDev/
├── main.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── static/
    ├── index.html
    ├── style.css
    └── script.js

Requirements

* Python 3.12 or newer.
* Google Gemini API key.
* Internet connection for Gemini API requests.
* Windows for the current native workspace folder selection workflow.

Installation

Clone the repository:

git clone https://github.com/Blitk/MiniDev-Autonomous.git
cd MiniDev-Autonomous

Create a virtual environment:

python -m venv .venv

Activate it on Windows:

.venv\Scripts\activate

Install dependencies:

pip install -r requirements.txt

Create a .env file based on .env.example:

GEMINI_API_KEY=your_api_key_here

Start the application:

uvicorn main:app --host 127.0.0.1 --port 8000

Open the application in your browser:

http://127.0.0.1:8000

Select a workspace directory and submit a development task.

Configuration

The following execution limits can be adjusted in main.py:

Setting	Default	Description
MAX_AGENT_TURNS	8	Maximum agent interaction turns
MAX_AGENT_OPERATIONS	20	Maximum filesystem operations
MAX_REVIEW_CYCLES	2	Maximum correction attempts
MAX_FILE_SIZE	1 MB	Maximum file size for supported operations
MAX_REVIEW_FILES	30	Maximum files included in review
MAX_REVIEW_CONTEXT	100,000 characters	Maximum review context

Project Status

Under development — functional prototype.

The initial application structure, workspace management, controlled filesystem tools, autonomous execution flow, review and correction mechanism, and web interface have been implemented.

Integration testing, security hardening, and reliability improvements are still in progress. The current implementation should not be considered production-ready.

Roadmap

* [x]	Backend configuration and FastAPI application
* [x]	Gemini SDK integration
* [x]	Workspace selection
* [x]	Workspace path validation
* [x]	Controlled filesystem tools
* [x]	Autonomous planning and execution flow
* [x]	Independent review and correction mechanism
* [x]	Web interface
* [x]	Execution activity tracking
* [x]	Final execution reports
* [ ]	Gemini function-calling integration tests
* [ ]	Filesystem operation tests
* [ ]	Concurrency and security hardening
* [ ]	End-to-end validation
* [ ]	Documentation improvements

License

This project is licensed under the MIT License.
