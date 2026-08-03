"""Streamlit page for managing the local Go knowledge base."""

import hashlib
from datetime import datetime
from pathlib import Path

import streamlit as st

from src.config import settings
from src.components.ui import page_intro, setup_page
from src.services.chat_service import clear_cached_chat_resources
from src.services.knowledge_base import LocalGoKnowledgeBase


setup_page("知识库", "📚", active="知识库")

knowledge_dir = Path(settings.knowledge_base_path)
vector_store_dir = Path(settings.vector_store_path)
index_path = vector_store_dir / "go_knowledge.faiss"
metadata_path = vector_store_dir / "go_knowledge.json"
supported_suffixes = {".txt", ".pdf"}

knowledge_dir.mkdir(parents=True, exist_ok=True)


def list_documents() -> list[Path]:
    """Return supported knowledge documents in a stable display order."""

    return sorted(
        (
            path
            for path in knowledge_dir.rglob("*")
            if path.is_file() and path.suffix.lower() in supported_suffixes
        ),
        key=lambda path: path.relative_to(knowledge_dir).as_posix().lower(),
    )


page_intro(
    "知识库管理",
    "集中维护围棋学习资料，并构建完全本地化的 FAISS 检索索引。",
    eyebrow="LOCAL KNOWLEDGE",
)

if notice := st.session_state.pop("knowledge_notice", None):
    st.success(notice)

documents = list_documents()
index_ready = index_path.is_file() and metadata_path.is_file()

status_column, document_column, privacy_column = st.columns(3)
with status_column:
    st.metric("知识库状态", "索引可用" if index_ready else "尚未构建")
with document_column:
    st.metric("资料数量", len(documents))
with privacy_column:
    st.metric("检索方式", "本地运行")

if index_ready:
    index_time = max(index_path.stat().st_mtime, metadata_path.stat().st_mtime)
    st.success(
        "FAISS 索引和元数据文件均已生成。"
        f"最后更新时间：{datetime.fromtimestamp(index_time):%Y-%m-%d %H:%M:%S}"
    )
else:
    st.info("请上传资料后点击“重新构建知识库”生成索引。")

st.subheader("已有资料")
if documents:
    for document in documents:
        relative_name = document.relative_to(knowledge_dir).as_posix()
        st.write(f"• {relative_name}（{document.stat().st_size / 1024:.1f} KB）")
else:
    st.write("暂无 TXT 或 PDF 资料。")

st.divider()
st.subheader("添加资料")
uploaded_files = st.file_uploader(
    "选择 TXT 或 PDF 文件",
    type=["txt", "pdf"],
    accept_multiple_files=True,
    help="文件会自动保存到 data/knowledge/，保存后请重新构建知识库。",
)

if uploaded_files:
    upload_fingerprint = tuple(
        (
            uploaded_file.name,
            hashlib.sha256(uploaded_file.getvalue()).hexdigest(),
        )
        for uploaded_file in uploaded_files
    )
else:
    upload_fingerprint = ()

if (
    upload_fingerprint
    and upload_fingerprint != st.session_state.get("saved_upload_fingerprint")
):
    saved_names: list[str] = []
    try:
        for uploaded_file in uploaded_files:
            safe_name = Path(uploaded_file.name).name
            suffix = Path(safe_name).suffix.lower()
            if not safe_name or suffix not in supported_suffixes:
                raise ValueError(f"不支持的文件：{uploaded_file.name}")
            (knowledge_dir / safe_name).write_bytes(uploaded_file.getvalue())
            saved_names.append(safe_name)
    except (OSError, ValueError) as exc:
        st.error(f"文件保存失败：{exc}")
    else:
        st.session_state["saved_upload_fingerprint"] = upload_fingerprint
        st.session_state["knowledge_notice"] = (
            f"已保存 {len(saved_names)} 个文件：{', '.join(saved_names)}"
        )
        st.rerun()

st.divider()
st.subheader("构建检索索引")
st.write("该操作会读取全部 TXT/PDF 资料，重新切分文本并覆盖现有 FAISS 索引。")

if st.button("重新构建知识库", type="primary"):
    try:
        with st.spinner("正在读取资料、切分文本并生成 FAISS 索引……"):
            knowledge_base = LocalGoKnowledgeBase(
                knowledge_dir=knowledge_dir,
                persist_dir=vector_store_dir,
            )
            chunk_count = knowledge_base.indexed_chunk_count
    except Exception as exc:
        st.error(f"知识库构建失败：{exc}")
    else:
        clear_cached_chat_resources()
        st.session_state["knowledge_notice"] = (
            f"知识库构建完成：共处理 {len(list_documents())} 个文件，"
            f"生成 {chunk_count} 个文本片段。"
        )
        st.rerun()
