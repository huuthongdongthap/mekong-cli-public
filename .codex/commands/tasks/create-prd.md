---
codex-command: "/tasks/create-prd"
source: ".claude/commands/tasks/create-prd.md"
invocation: "mekong tasks/create-prd $ARGUMENTS"
description: "Create Product Requirement Document"
argument-hint: "$ARGUMENTS"
allowed-tools: "default"
content-sha256: "72e5029e14f2173c7443b9342e52fe04f1b23471f31e1c75d0436072c86b7c3a"
---

# /tasks/create-prd

Run this Mekong command through the project CLI from `/Users/mac/mekong-cli`.

```bash
mekong tasks/create-prd $ARGUMENTS
```

## Source Command

// turbo

# /create-prd - PRD Generator

Generate comprehensive Product Requirement Document.

## Usage

```
/create-prd [product-name]
```

## Claude Prompt Template

```
PRD Generation workflow:

Create PRD with sections:

# {Product Name} - PRD

## Overview
- Problem statement
- Solution summary
- Target users

## Goals & Success Metrics
- Primary goals
- KPIs
- Success criteria

## User Stories
- As a {user}, I want to {action}, so that {benefit}

## Requirements
### Functional Requirements
- FR1: {requirement}

### Non-Functional Requirements
- Performance: {spec}
- Security: {spec}
- Scalability: {spec}

## Technical Approach
- Architecture
- Tech stack
- Integrations

## Timeline
- Phase 1: {scope} - {duration}
- Phase 2: {scope} - {duration}

## Risks & Mitigations
- Risk 1: {description} → Mitigation: {approach}

Save to: docs/prd/{product}.md
```

## Example Output

```
📋 PRD Created: Client Portal

Sections:
- Overview ✅
- Goals (3 defined) ✅
- User Stories (8) ✅
- Requirements (15 FR, 5 NFR) ✅
- Timeline (3 phases) ✅

📁 Saved: docs/prd/client-portal.md
```
