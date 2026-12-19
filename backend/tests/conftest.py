import os

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://judge_panel:local_dev_only_change_me@localhost:5432/judge_panel",
)
