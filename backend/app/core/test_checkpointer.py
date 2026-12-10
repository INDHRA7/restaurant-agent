from backend.app.core.checkpointer import init_checkpointer

checkpointer = init_checkpointer()

print("PostgreSQL Checkpointer initialized successfully!")
print("Checkpointer:", type(checkpointer).__name__)