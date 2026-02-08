#!/usr/bin/env python3
"""Generate an audio tutorial for the DriftlessAF agentic framework using espeak-ng."""

import subprocess
import os
import tempfile

# Tutorial script broken into chapters for processing
CHAPTERS = [
    ("intro", """
Welcome to the DriftlessAF Audio Tutorial.

This tutorial will walk you through DriftlessAF, Chainguard's foundational agentic framework for building AI-powered automation and resilient GitHub reconcilers. By the end, you'll understand the architecture, the key components, and how they all fit together.

Let's start with the big picture.
"""),

    ("ch1_what_is", """
Chapter 1: What is DriftlessAF?

DriftlessAF is a production-ready Go framework designed for building intelligent automation systems. It combines three powerful pillars: AI agent executors for Claude and Gemini, a robust work queue system with Google Cloud Storage persistence, and reconciliation infrastructure inspired by Kubernetes controller patterns.

Think of it as the backbone for building systems that can process work items asynchronously, use AI to make decisions, and recover gracefully from failures. The name driftless reflects its goal: keeping systems in their desired state without configuration drift.

The codebase is substantial, with around 187 Go source files and 77 test files. It uses Go generics extensively for type safety and follows interface-based design for clean separation of concerns.
"""),

    ("ch2_agents", """
Chapter 2: The Agents Framework.

Let's dive into the AI agent infrastructure, found in the agents directory. This is the brain of the framework.

The Executor Layer.

At the core are two executor implementations: one for Anthropic's Claude, and one for Google's Gemini. Both follow the same pattern: a generic, type-safe Execute function that takes a request type and returns a response type.

The Claude executor is the primary one. It supports prompt template rendering with variable binding, multi-turn conversation management, tool and function calling with handlers, extended thinking mode for complex reasoning, and automatic retry with exponential backoff for rate limits. The default model is Claude Sonnet 4, with max tokens of 8192 and a temperature of 0.1.

The Google executor provides similar capabilities using Gemini models via Vertex AI, including function calling with structured parameters and thinking mode.

The Prompt Builder.

One of the most elegant pieces is the PromptBuilder. It works like SQL prepared statements but for AI prompts. You define a template with placeholders, then bind values safely. It has three binding methods: BindStringLiteral for developer-controlled strings, BindJSON for user data that gets escaped as JSON, and BindXML for XML formatting. This design prevents prompt injection vulnerabilities by default. Prompt instances are immutable, meaning each bind operation returns a new instance.

Tool Calling.

The toolcall package defines the tools that AI agents can use during execution. WorktreeTools provide file operations on git worktrees: reading files, writing files, listing files, creating directories, and deleting files. FindingTools provide CI/CD finding retrieval: getting details and logs for findings. These are implementation-agnostic, meaning the tool definitions don't depend on heavy external dependencies.

Result Extraction.

After an AI agent responds, the result package extracts structured JSON from the response. It handles multiple formats: JSON wrapped in markdown code blocks, generic code blocks, or inline JSON. The Extract function is generic, so you get type-safe unmarshaling directly to your Go struct.

Evaluations and Judging.

The evals package provides a generic tracing system for recording and evaluating agent behavior. It includes Tracer, Trace, and ToolCall types, all generic for type safety. Traces are thread-safe, record timing automatically, and support callbacks for evaluation.

The judge package builds on this with LLM-based evaluation. It uses one AI model to grade the output of another, scoring on a zero to one scale using single-criterion rubrics.

Metrics.

The metrics package integrates with OpenTelemetry to track AI operations: prompt tokens used, completion tokens used, and number of tool calls. It degrades gracefully if metrics instrumentation isn't available.
"""),

    ("ch3_workqueue", """
Chapter 3: The Workqueue System.

The workqueue directory contains the distributed work processing system. This is the muscle of the framework.

Core Abstractions.

The workqueue defines a clean Interface with methods like Queue, Enumerate, and Get. Work items move through well-defined states: QueuedKey for items waiting to be processed, OwnedInProgressKey for items currently being worked on with heartbeat, and DeadLetteredKey for items that failed after maximum retries.

GCS-Backed Implementation.

The production implementation uses Google Cloud Storage for persistence. It provides persistent state across restarts, lease-based ownership with configurable refresh intervals, Prometheus metrics for observability, and metadata-based priority and retry tracking. This means your work survives service restarts and can be observed in real time.

In-Memory Implementation.

For testing and local development, the inmem package provides a fast, map-based implementation with no external dependencies. It implements the same interface, so your code works identically in tests and production.

Hyperqueue.

The hyperqueue package provides sharded routing across multiple queue backends. It uses FNV consistent hashing to distribute keys and implements a transparent gRPC service layer. This is how the system scales horizontally.

The Dispatcher.

The dispatcher is what actually processes work. It supports concurrent work processing with configurable batch sizes, orphaned work detection and requeue, seed tool calls for async operations, and sophisticated error handling. The backoff strategy uses a 30-second base period with exponential increase up to a maximum of 10 minutes.

Error Handling.

The workqueue has rich error semantics. NonRetriableError marks permanent failures that go straight to the dead letter queue. RequeueAfter requests a retry with a specific delay. QueueKeys enqueues dependent work items. This gives you fine-grained control over how failures are handled.
"""),

    ("ch4_reconcilers", """
Chapter 4: The Reconcilers.

Reconcilers are domain-specific processors found in the reconcilers directory. They follow the Kubernetes reconciliation pattern: observe current state, compare to desired state, and take action to close the gap.

GitHub Reconciler.

The GitHub reconciler is the most feature-rich. It processes GitHub resources: issues, pull requests, and file paths. It has several sub-components.

CloneManager handles git worktree management: cloning repositories with caching and automatic cleanup.

ChangeManager handles git change operations: branching, committing, and pushing. It integrates with CI/CD findings.

StatusManager tracks reconciliation status through GitHub check runs, updating PR checks as work progresses.

GitSign integrates with Sigstore for git commit signing and verification.

IssueManager handles GitHub issue operations like comment creation and label management.

APK Reconciler.

The APK reconciler processes Alpine package updates, used with Wolfi and Chainguard OS packages.

OCI Reconciler.

The OCI reconciler processes OCI container image digests with immutable, digest-based processing. It includes its own status manager for tracking reconciliation state via OCI attestations.
"""),

    ("ch5_integration", """
Chapter 5: How It All Fits Together.

Let me walk you through how these components integrate in a real scenario: the GitHub PR AutoFix example.

Step one: A pull request is created or updated on GitHub. This event is captured and queued as a work item in the workqueue.

Step two: The dispatcher picks up the work item and invokes the reconciler function.

Step three: The GitHub reconciler's CloneManager clones the repository into a git worktree.

Step four: The reconciler builds a prompt using the PromptBuilder, safely incorporating PR details and CI findings.

Step five: The Claude executor runs the AI agent, which can use WorktreeTools to read and modify files in the worktree. The agent analyzes the code, identifies issues, and makes fixes.

Step six: The ChangeManager commits the changes and pushes them to a fix branch. The StatusManager updates the GitHub check run with the results.

Step seven: If the process fails transiently, the workqueue retries with exponential backoff. If it fails permanently, the item goes to the dead letter queue for investigation.

This entire flow is observable through OpenTelemetry metrics and Prometheus, making it production-ready.
"""),

    ("ch6_patterns", """
Chapter 6: Key Design Patterns.

Let's summarize the architectural patterns that make DriftlessAF effective.

First, Generic Type Safety. Go generics are used throughout, from executors to evals to judges. This catches errors at compile time rather than runtime.

Second, Interface-Based Design. Every major component is defined as an interface, making testing and alternative implementations straightforward.

Third, Immutable Prompts. The PromptBuilder returns new instances on every operation, preventing accidental mutation and injection vulnerabilities.

Fourth, Rich Error Semantics. The workqueue's error types, such as NonRetriableError and RequeueAfter, give precise control over failure handling.

Fifth, Graceful Degradation. Components like metrics continue functioning even when instrumentation is unavailable.

Sixth, Context-Based Control. Go contexts are used extensively for cancellation and deadline propagation.

And seventh, Thread Safety. All core components are safe for concurrent use, which is essential for the dispatcher's parallel processing.
"""),

    ("ch7_getting_started", """
Chapter 7: Getting Started.

To use DriftlessAF in your own project, you'd import it as a Go module. You'll need Go 1.25 or later. For production deployments, you'll need a Google Cloud Storage bucket for the workqueue, Vertex AI access for Claude or Gemini, and GitHub credentials for the reconcilers.

The examples directory is the best starting point. The github-pr-autofix example demonstrates the full integration of all components and can serve as a template for your own AI-powered automation.

That concludes the DriftlessAF audio tutorial. You now have a solid understanding of the three pillars: the AI agents framework for intelligent decision-making, the workqueue system for resilient work processing, and the reconcilers for domain-specific automation. Together, they form a powerful foundation for building production-grade AI-driven systems. Happy building!
"""),
]


def generate_chapter_wav(text, output_wav, speed=155, pitch=50):
    """Generate a WAV file from text using espeak-ng."""
    # Use espeak-ng with English voice, moderate speed for clarity
    cmd = [
        'espeak-ng',
        '-v', 'en-us',       # American English voice
        '-s', str(speed),     # Speed (words per minute, default ~175)
        '-p', str(pitch),     # Pitch (0-99, default 50)
        '-a', '90',           # Amplitude (0-200, default 100)
        '-w', output_wav,     # Write to WAV file
        text.strip()
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_mp3 = os.path.join(script_dir, 'driftlessaf-tutorial.mp3')

    with tempfile.TemporaryDirectory() as tmpdir:
        wav_files = []

        for i, (name, text) in enumerate(CHAPTERS):
            print(f"  Generating chapter {i+1}/{len(CHAPTERS)}: {name}...")
            wav_path = os.path.join(tmpdir, f'{i:02d}_{name}.wav')
            generate_chapter_wav(text, wav_path)
            wav_files.append(wav_path)

        # Create a file list for ffmpeg concatenation
        list_file = os.path.join(tmpdir, 'files.txt')
        with open(list_file, 'w') as f:
            for wav in wav_files:
                f.write(f"file '{wav}'\n")

        print("  Concatenating and converting to MP3...")

        # Concatenate all WAV files and convert to MP3
        subprocess.run([
            'ffmpeg', '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', list_file,
            '-codec:a', 'libmp3lame',
            '-b:a', '128k',
            '-ar', '44100',
            '-ac', '1',
            output_mp3
        ], check=True, capture_output=True)

    size_mb = os.path.getsize(output_mp3) / (1024 * 1024)
    duration_cmd = subprocess.run(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
         '-of', 'default=noprint_wrappers=1:nokey=1', output_mp3],
        capture_output=True, text=True
    )
    duration_secs = float(duration_cmd.stdout.strip())
    duration_mins = duration_secs / 60

    print(f"\nAudio tutorial generated successfully!")
    print(f"  File: {output_mp3}")
    print(f"  Size: {size_mb:.1f} MB")
    print(f"  Duration: {duration_mins:.1f} minutes")


if __name__ == '__main__':
    main()
