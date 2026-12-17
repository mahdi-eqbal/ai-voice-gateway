from pathlib import Path
from shutil import copyfile
roots='annotated_types anyio certifi click colorama fastapi h11 httpcore httpx idna pydantic pydantic_core sniffio starlette typing_extensions typing_inspection uvicorn'.split()
source=Path('.deps')
target=Path('runtime/retell-desktop-deps')
for item in source.iterdir():
    if not any(item.name in (root,root+'.py') or item.name.startswith(root+'-') for root in roots):
        continue
    for f in (item.rglob('*') if item.is_dir() else [item]):
        if f.is_file() and '__pycache__' not in f.parts:
            out=target/f.relative_to(source)
            out.parent.mkdir(parents=True,exist_ok=True)
            copyfile(f,out)
