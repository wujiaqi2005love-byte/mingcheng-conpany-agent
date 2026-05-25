"""一键启动脚本 — 名诚印务制本有限公司官网 + AI 客服"""
import os
import sys

if __name__ == "__main__":
    # 设置 UTF-8 编码，解决 Windows 控制台中文输出问题
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    project_root = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_root)
    sys.path.insert(0, project_root)
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
