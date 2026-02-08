# DriftlessAF Audio Tutorial - Transcript

**Duration:** ~12 minutes
**Audio file:** `driftlessaf-tutorial.mp3`

---

## Introduction

Welcome to the DriftlessAF Audio Tutorial.

This tutorial will walk you through DriftlessAF, Chainguard's foundational agentic framework for building AI-powered automation and resilient GitHub reconcilers. By the end, you'll understand the architecture, the key components, and how they all fit together.

---

## Chapter 1: What is DriftlessAF?

DriftlessAF is a production-ready Go framework designed for building intelligent automation systems. It combines three powerful pillars: AI agent executors for Claude and Gemini, a robust work queue system with Google Cloud Storage persistence, and reconciliation infrastructure inspired by Kubernetes controller patterns.

Think of it as the backbone for building systems that can process work items asynchronously, use AI to make decisions, and recover gracefully from failures. The name "driftless" reflects its goal: keeping systems in their desired state without configuration drift.

The codebase is substantial, with around 187 Go source files and 77 test files. It uses Go generics extensively for type safety and follows interface-based design for clean separation of concerns.

---

## Chapter 2: The Agents Framework

Let's dive into the AI agent infrastructure, found in the `agents/` directory. This is the brain of the framework.

### The Executor Layer

At the core are two executor implementations: one for Anthropic's Claude, and one for Google's Gemini. Both follow the same pattern: a generic, type-safe `Execute` function that takes a request type and returns a response type.

The Claude executor (`agents/executor/claudeexecutor`) is the primary one. It supports:
- Prompt template rendering with variable binding
- Multi-turn conversation management
- Tool and function calling with handlers
- Extended thinking mode for complex reasoning
- Automatic retry with exponential backoff for rate limits

The default model is Claude Sonnet 4, with max tokens of 8192 and a temperature of 0.1.

The Google executor (`agents/executor/googleexecutor`) provides similar capabilities using Gemini models via Vertex AI, including function calling with structured parameters and thinking mode.

### The Prompt Builder

One of the most elegant pieces is the PromptBuilder (`agents/promptbuilder`). It works like SQL prepared statements but for AI prompts. You define a template with placeholders, then bind values safely. It has three binding methods:
- `BindStringLiteral` for developer-controlled strings
- `BindJSON` for user data that gets escaped as JSON
- `BindXML` for XML formatting

This design prevents prompt injection vulnerabilities by default. Prompt instances are immutable - each bind operation returns a new instance.

### Tool Calling

The `toolcall` package defines the tools that AI agents can use during execution:
- **WorktreeTools**: File operations on git worktrees (read, write, list, create, delete)
- **FindingTools**: CI/CD finding retrieval (get details, get logs)

These are implementation-agnostic, with adapter sub-packages for both Claude and Google tool formats.

### Result Extraction

The `result` package extracts structured JSON from AI responses. It handles multiple formats: JSON in markdown code blocks, generic code blocks, or inline JSON. The `Extract` function is generic for type-safe unmarshaling.

### Evaluations and Judging

The `evals` package provides a generic tracing system with `Tracer`, `Trace`, and `ToolCall` types. Traces are thread-safe and record timing automatically.

The `judge` package provides LLM-based evaluation, using one AI model to grade another's output on a 0.0-1.0 scale.

### Metrics

The `metrics` package integrates with OpenTelemetry to track prompt tokens, completion tokens, and tool calls. It degrades gracefully if instrumentation isn't available.

---

## Chapter 3: The Workqueue System

The `workqueue/` directory contains the distributed work processing system. This is the muscle of the framework.

### Core Abstractions

Work items move through well-defined states:
- **QueuedKey**: Items waiting to be processed
- **OwnedInProgressKey**: Items being worked on with heartbeat
- **DeadLetteredKey**: Items that failed after max retries

### GCS-Backed Implementation

The production implementation (`workqueue/gcs`) uses Google Cloud Storage for persistence: lease-based ownership, Prometheus metrics, and metadata-based priority/retry tracking.

### In-Memory Implementation

The `inmem` package provides a fast, map-based implementation for testing with no external dependencies.

### Hyperqueue

The `hyperqueue` package provides sharded routing using FNV consistent hashing across multiple queue backends with a transparent gRPC layer.

### The Dispatcher

The dispatcher handles concurrent work processing with configurable batch sizes, orphaned work detection, and exponential backoff (30s base, 10m max).

### Error Handling

- `NonRetriableError`: Permanent failures -> dead letter queue
- `RequeueAfter(duration)`: Retry with specific delay
- `QueueKeys()`: Enqueue dependent work items

---

## Chapter 4: The Reconcilers

Reconcilers follow the Kubernetes pattern: observe current state, compare to desired state, take action.

### GitHub Reconciler

The most feature-rich, processing issues, PRs, and file paths with sub-components:
- **CloneManager**: Git worktree management with caching
- **ChangeManager**: Branching, committing, pushing
- **StatusManager**: GitHub check run tracking
- **GitSign**: Sigstore commit signing
- **IssueManager**: Issue comments and labels

### APK Reconciler

Processes Alpine package updates for Wolfi and Chainguard OS.

### OCI Reconciler

Processes OCI container image digests with attestation-based status tracking.

---

## Chapter 5: How It All Fits Together

Using the GitHub PR AutoFix example (`examples/github-pr-autofix`):

1. PR created/updated on GitHub -> queued in workqueue
2. Dispatcher picks up work item -> invokes reconciler
3. CloneManager clones repository into git worktree
4. PromptBuilder constructs prompt with PR details and CI findings
5. Claude executor runs AI agent with WorktreeTools
6. ChangeManager commits and pushes fixes; StatusManager updates checks
7. On failure: exponential backoff retry or dead letter queue

The entire flow is observable through OpenTelemetry and Prometheus.

---

## Chapter 6: Key Design Patterns

1. **Generic Type Safety**: Go generics throughout for compile-time error catching
2. **Interface-Based Design**: Clean separation enabling testing and alternatives
3. **Immutable Prompts**: New instances on every operation prevent injection
4. **Rich Error Semantics**: Fine-grained failure control
5. **Graceful Degradation**: Components work even without instrumentation
6. **Context-Based Control**: Go contexts for cancellation and deadlines
7. **Thread Safety**: All core components safe for concurrent use

---

## Chapter 7: Getting Started

- Import as `chainguard.dev/driftlessaf` (requires Go 1.25+)
- Production needs: GCS bucket, Vertex AI access, GitHub credentials
- Start with `examples/github-pr-autofix` as a template

---

*Generated from the DriftlessAF codebase analysis.*
