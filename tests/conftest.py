import os

# Tests must never send traces, even if the developer's shell has tracing turned on.
os.environ["LANGSMITH_TRACING_V2"] = "false"
