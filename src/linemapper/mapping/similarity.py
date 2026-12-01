"""Step 4: content_sim, context_sim, combined score.

Each method is a function returning a score in [0, 1] (1 = identical), listed by
name in a table so LineMapper and the combo comparison can pick one:

    CONTENT = {"levenshtein": ..., ...}  # (old_line, new_line) -> score
    CONTEXT = {"cosine": ..., ...}  # (old_context, new_context) -> score

config.CONTENT_METHOD / config.CONTEXT_METHOD name the defaults.
"""
