MiniDev Autonomous

An autonomous AI-powered development assistant that can plan, inspect, create, modify, and organize files within a user-authorized workspace.

MiniDev Autonomous is a lightweight local development assistant built with Python, FastAPI, and Google Gemini. It receives development tasks, analyzes the selected workspace, creates an execution plan, performs file operations, and reviews its own changes until the task is completed or an execution limit is reached.

The goal is to explore how AI agents can assist with real software development tasks while maintaining strict workspace boundaries and controlled file access.

Features

* Autonomous execution: plans and executes multi-step development tasks.
* Workspace inspection: analyzes existing files and directory structures.
* File management: creates, reads, edits, deletes, and renames files and directories.
* Self-review: evaluates the results and attempts corrections when necessary.
* Execution reporting: summarizes completed operations and modified files.
* Workspace isolation: restricts file operations to the directory explicitly authorized by the user.
* Lightweight architecture: no database, Docker, or frontend frameworks.

Tech Stack

Technology	Purpose
Python 3.12+	Core application
FastAPI	Backend and API
Google Gemini API	AI reasoning and task planning
HTML	Web interface
CSS	Interface styling
JavaScript	Frontend interactions

How It Works

MiniDev follows an autonomous execution cycle:

1. Receive: the user describes a development task.
2. Inspect: the agent analyzes the authorized workspace.
3. Plan: Gemini generates an execution plan.
4. Execute: the backend performs the requested file operations through controlled tools.
5. Review: the agent checks the resulting changes.
6. Correct: if necessary, the agent performs additional operations.
7. Report: the user receives a summary of the work.

The process stops when the task is completed or an execution limit is reached.

Security

MiniDev is designed around a restricted workspace permission model.

* File operations are limited to the selected workspace.
* Path traversal attempts are rejected.
* Symbolic links cannot be used to escape the authorized directory.
* The application’s own directory is protected.
* The AI does not receive unrestricted filesystem access.
* File operations are validated by the backend.
* Execution limits help prevent uncontrolled agent loops and excessive API usage.

Important: MiniDev does not execute arbitrary shell commands or programs in its initial version. Its autonomy is limited to controlled filesystem operations.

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

* Python 3.12 or newer
* Google Gemini API key
* Internet connection for Gemini API requests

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

Create a .env file based on .env.example and configure your Gemini API key:

GEMINI_API_KEY=your_api_key_here

Start the application:

uvicorn main:app --reload

Open the application in your browser:

http://127.0.0.1:8000

Project Status

Under development.

The project is being developed incrementally, starting with workspace security and file management before implementing the autonomous agent and web interface.

Roadmap

* [ ]	Backend configuration and Gemini integration
* [ ]	Secure workspace selection
* [ ]	Controlled filesystem tools
* [ ]	Autonomous planning and execution
* [ ]	Automatic review and correction
* [ ]	Web interface
* [ ]	Execution activity tracking
* [ ]	Final reports
* [ ]	Tests and documentation

License

MIT License.
