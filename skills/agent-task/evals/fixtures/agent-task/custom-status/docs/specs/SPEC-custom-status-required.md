# SPEC: Required Custom Status Fixture

The required review target is `In Review`. If no available transition has that exact destination,
the lifecycle must preserve the last verified status and fail closed without a transition attempt.
