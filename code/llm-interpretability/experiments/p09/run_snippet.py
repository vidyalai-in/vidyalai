import os, runpy
os.chdir(os.path.expanduser("~/.cache/vidyalai-scratch"))      # the article's listing runs from this folder
runpy.run_path("p09/scripts/snippet.py", run_name="__main__")
