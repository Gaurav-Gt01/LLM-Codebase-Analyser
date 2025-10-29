##LLM-Driven Codebase Analyser

This is  prototype for an advanced, LLM-driven static analysis tool. It accepts a heterogeneous codebase (C++, Java, Python, JavaScript, etc.) as a .zip file, builds a unified Code Property Graph (CPG), and leverages a Large Language Model (Gemini) to generate high-level diagrams and reports.

The primary goal is to automatically analyze complex, multi-language projects and produce human-readable:

- Data Flow Diagrams (DFDs)

- User Interaction Diagrams (UIDs)

- Cross-layer Call Chains

- Metadata Reports

- High-Level Architecture

The entire application is orchestrated with Docker Compose and runs in three main containers:

Frontend (Nginx): A simple HTML/JS/CSS web interface to upload a project.

Backend (FastAPI): A Python server that handles the file, manages the analysis pipeline, and serves the results.

Analysis (Joern): The Joern server, which ingests the source code and generates the queryable Code Property Graph.
