"""文档索引模块 — 加载公司资料并构建可检索索引"""
import os
import re
import json
import pickle
from pathlib import Path
from typing import Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

DATA_DIR = Path(__file__).parent / "data"
CACHE_FILE = Path(__file__).parent / "index_cache.pkl"

# 中文分词的简单实现：按标点、换行切分，同时保留 n-gram 字符级特征
def _tokenize_chinese(text: str) -> str:
    """将中文文本按标点和空格切分，TF-IDF 向量器会进一步处理"""
    text = re.sub(r'[，。！？；：、\n\r\t]+', ' ', text)
    text = re.sub(r'[^一-鿿\w\s]', ' ', text)
    return text


def _extract_pdf_text(filepath: Path) -> str:
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(filepath))
        texts = []
        for page in reader.pages:
            t = page.extract_text()
            if t:
                texts.append(t)
        return "\n".join(texts)
    except Exception as e:
        return f"[PDF 读取失败: {e}]"


def _extract_excel_text(filepath: Path) -> str:
    try:
        import openpyxl
        wb = openpyxl.load_workbook(filepath, data_only=True)
        parts = []
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            parts.append(f"【工作表: {sheet_name}】")
            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                continue
            for row in rows:
                row_vals = [str(v) if v is not None else "" for v in row]
                parts.append(" | ".join(row_vals))
        return "\n".join(parts)
    except Exception as e:
        return f"[Excel 读取失败: {e}]"


def _extract_image_text(filepath: Path) -> str:
    """图片文件暂不做 OCR，仅记录文件信息供参考"""
    try:
        from PIL import Image
        img = Image.open(filepath)
        info = {
            "文件名": filepath.name,
            "尺寸": f"{img.width}x{img.height}",
            "格式": img.format,
        }
        return f"[图片文件] {json.dumps(info, ensure_ascii=False)}"
    except Exception as e:
        return f"[图片文件: {filepath.name}]"


def _extract_text_file(filepath: Path) -> str:
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        try:
            with open(filepath, "r", encoding="gbk") as f:
                return f.read()
        except Exception as e:
            return f"[文件读取失败: {e}]"


EXTENSIONS = {
    ".pdf": _extract_pdf_text,
    ".xlsx": _extract_excel_text,
    ".xlsm": _extract_excel_text,
    ".png": _extract_image_text,
    ".jpg": _extract_image_text,
    ".jpeg": _extract_image_text,
    ".txt": _extract_text_file,
    ".md": _extract_text_file,
}


class DocumentIndexer:
    def __init__(self):
        self.documents: list[dict] = []       # [{"source": str, "chunk": str}]
        self.chunks: list[str] = []
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.tfidf_matrix = None

    def scan_and_index(self, force: bool = False) -> int:
        """扫描 data 目录，提取文本并构建 TF-IDF 索引。返回文档块数量。"""
        if not force and CACHE_FILE.exists():
            return self._load_cache()

        self.documents = []
        self.chunks = []

        if not DATA_DIR.exists():
            DATA_DIR.mkdir(parents=True)

        files = sorted(DATA_DIR.iterdir())
        for filepath in files:
            if filepath.name.startswith('.') or filepath.name == 'README.txt':
                continue
            ext = filepath.suffix.lower()
            extractor = EXTENSIONS.get(ext)
            if extractor is None:
                continue

            full_text = extractor(filepath)
            if not full_text or not full_text.strip():
                continue

            # 分块：每块约 500 字符，按段落/句子边界切分
            chunks = self._split_text(full_text, chunk_size=500)
            for chunk in chunks:
                self.documents.append({"source": filepath.name, "chunk": chunk})
                self.chunks.append(chunk)

        # 构建 TF-IDF 索引
        if self.chunks:
            self.vectorizer = TfidfVectorizer(
                tokenizer=lambda x: _tokenize_chinese(x).split(),
                max_features=2000,
                norm='l2',
            )
            self.tfidf_matrix = self.vectorizer.fit_transform(self.chunks)
        else:
            self.vectorizer = None
            self.tfidf_matrix = None

        if self.chunks:
            self._save_cache()
        return len(self.chunks)

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        """检索与查询最相关的文档块"""
        if not self.chunks or self.vectorizer is None or self.tfidf_matrix is None:
            return []

        try:
            query_vec = self.vectorizer.transform([_tokenize_chinese(query)])
            similarities = cosine_similarity(query_vec, self.tfidf_matrix).flatten()
            top_indices = np.argsort(similarities)[::-1][:top_k]

            results = []
            for idx in top_indices:
                if similarities[idx] > 0.01:
                    results.append(self.documents[idx])
            return results
        except Exception:
            return []

    def get_all_context(self) -> str:
        """获取所有文档内容的拼接文本（用于文档总量较少时）"""
        if not self.chunks:
            return "暂无内部文档资料。"
        total_chars = sum(len(c) for c in self.chunks)
        if total_chars > 8000:
            # 文档太多，只取前 8000 字符
            combined = ""
            for c in self.chunks:
                if len(combined) + len(c) > 8000:
                    break
                combined += c + "\n---\n"
            return combined
        return "\n---\n".join(self.chunks)

    def get_file_list(self) -> list[str]:
        """返回已索引的文件列表"""
        files = set()
        for doc in self.documents:
            files.add(doc["source"])
        return sorted(files)

    def _split_text(self, text: str, chunk_size: int = 500) -> list[str]:
        """将长文本按段落和句子边界分块"""
        paragraphs = text.split('\n')
        chunks = []
        current = ""
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            # 对长段落进一步按句号切分
            if len(para) > chunk_size:
                sentences = re.split(r'(?<=[。！？])', para)
                for sent in sentences:
                    sent = sent.strip()
                    if not sent:
                        continue
                    if len(current) + len(sent) > chunk_size and current:
                        chunks.append(current.strip())
                        current = sent
                    else:
                        current += sent
            else:
                if len(current) + len(para) > chunk_size and current:
                    chunks.append(current.strip())
                    current = para
                else:
                    current += '\n' + para if current else para

        if current.strip():
            chunks.append(current.strip())
        return chunks

    def _save_cache(self):
        try:
            with open(CACHE_FILE, 'wb') as f:
                pickle.dump({
                    "documents": self.documents,
                    "chunks": self.chunks,
                }, f)
        except Exception:
            pass

    def _load_cache(self) -> int:
        try:
            with open(CACHE_FILE, 'rb') as f:
                data = pickle.load(f)
                self.documents = data["documents"]
                self.chunks = data["chunks"]
            if self.chunks:
                self.vectorizer = TfidfVectorizer(
                    tokenizer=lambda x: _tokenize_chinese(x).split(),
                    max_features=2000,
                    norm='l2',
                )
                self.tfidf_matrix = self.vectorizer.fit_transform(self.chunks)
            return len(self.chunks)
        except Exception:
            return self.scan_and_index(force=True)


# 全局单例
indexer = DocumentIndexer()
