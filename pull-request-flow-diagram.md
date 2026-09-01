## PR and Merge Workflow

```mermaid
flowchart LR
    subgraph axis_review["5 Axis code review"]
        direction LR
        correctness["correctness"] --> readability["readability"]
        readability --> architecture["architecture"]
        architecture --> security["security"]
        security --> performance["performance"]
    end

    subgraph merge_path[" "]
        direction LR
        push_merge(["Pull Request"])
        using_skills["using-agent-skills"]
        code_review["code-review-and-quality"]
        git_workflow["git-workflow-and-versioning"]
        push_merge -->|"invokes"| using_skills
        using_skills -->|"routes"| code_review
        code_review -->|"routes"| git_workflow
    end

    code_review -->|"invokes"| correctness
```
