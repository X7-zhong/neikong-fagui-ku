"""
PDF 内容提取与数据导入工具
支持从 PDF 提取文本，并将结构化法规数据导入知识库
"""
import os
import json
import re
import sys

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
PDF_DIR = os.path.join(os.path.dirname(__file__), 'pdfs')
os.makedirs(DATA_DIR, exist_ok=True)


# ========== PDF 文本提取 ==========

def extract_text_from_pdf(pdf_path):
    """使用 pdfplumber 提取 PDF 文本"""
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            text = ''
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + '\n\n'
            return text.strip()
    except ImportError:
        print("请安装 pdfplumber: pip install pdfplumber")
        return None
    except Exception as e:
        print(f"PDF 提取出错: {e}")
        return None


def extract_and_save(pdf_path):
    """提取 PDF 文本并保存为 Markdown"""
    if not os.path.exists(pdf_path):
        print(f"文件不存在: {pdf_path}")
        return None

    text = extract_text_from_pdf(pdf_path)
    if not text:
        return None

    # 保存为 Markdown
    base = os.path.splitext(os.path.basename(pdf_path))[0]
    md_path = os.path.join(DATA_DIR, 'markdown', f"{base}.md")
    os.makedirs(os.path.dirname(md_path), exist_ok=True)

    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(f"# {base}\n\n{text}")

    print(f"已保存: {md_path}")
    return md_path


def batch_extract_pdfs():
    """批量提取 PDFs 目录下所有 PDF"""
    if not os.path.exists(PDF_DIR):
        print("PDF 目录不存在")
        return

    for fname in sorted(os.listdir(PDF_DIR)):
        if fname.endswith('.pdf'):
            pdf_path = os.path.join(PDF_DIR, fname)
            print(f"处理: {fname}")
            extract_and_save(pdf_path)
            print()


# ========== 条款解析 ==========

def parse_clauses_from_text(text, doc_title):
    """从文本中解析条款（按'第X条'模式分割）"""
    # 尝试按"第×条"分割
    pattern = r'(第[一二三四五六七八九十百千\d]+条[\s　]*[^\n]*)'
    parts = re.split(pattern, text)

    clauses = []
    i = 1
    while i < len(parts):
        clause_header = parts[i].strip()
        clause_content = parts[i+1].strip() if i+1 < len(parts) else ''
        # 截取到下一个"第X条"之前
        next_match = re.search(pattern, clause_content)
        if next_match:
            clause_content = clause_content[:next_match.start()].strip()

        clauses.append({
            'number': clause_header,
            'title': '',
            'content': clause_content
        })
        i += 2

    return clauses


# ========== JSON 导入 ==========

def import_json_to_db(json_path):
    """导入 JSON 数据到数据库"""
    from app import import_document, rebuild_fts

    if not os.path.exists(json_path):
        print(f"文件不存在: {json_path}")
        return

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if isinstance(data, dict):
        data = [data]

    count = 0
    for doc in data:
        doc_id = import_document(
            title=doc.get('title', ''),
            doc_number=doc.get('doc_number', ''),
            issuer=doc.get('issuer', ''),
            publish_date=doc.get('publish_date', ''),
            category=doc.get('category', ''),
            clauses=doc.get('clauses', []),
            md_content=doc.get('full_text', ''),
        )
        print(f"  导入成功: {doc.get('title')} (ID: {doc_id})")
        count += 1

    print(f"\n共导入 {count} 个文档")
    print("重建全文索引...")
    rebuild_fts()
    print("完成！")


def batch_import():
    """批量导入所有 JSON 数据"""
    json_dir = os.path.join(DATA_DIR, 'json')
    if not os.path.exists(json_dir):
        print(f"JSON 目录不存在: {json_dir}")
        return

    for fname in sorted(os.listdir(json_dir)):
        if fname.endswith('.json'):
            path = os.path.join(json_dir, fname)
            print(f"\n导入: {fname}")
            import_json_to_db(path)


# ========== HTML/Text 转换为结构化 JSON ==========

def text_to_structured_json(title, doc_number, issuer, publish_date,
                             category, full_text):
    """将纯文本转换为结构化 JSON"""
    clauses = parse_clauses_from_text(full_text, title)

    return {
        'title': title,
        'doc_number': doc_number,
        'issuer': issuer,
        'publish_date': publish_date,
        'category': category,
        'clauses': clauses,
        'full_text': full_text,
    }


if __name__ == '__main__':
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == 'extract':
            if len(sys.argv) > 2:
                extract_and_save(sys.argv[2])
            else:
                batch_extract_pdfs()
        elif cmd == 'import':
            if len(sys.argv) > 2:
                import_json_to_db(sys.argv[2])
            else:
                batch_import()
        elif cmd == 'parse':
            text = sys.stdin.read()
            clauses = parse_clauses_from_text(text, '')
            print(json.dumps(clauses, ensure_ascii=False, indent=2))
        else:
            print("用法: python extractor.py [extract|import|parse]")
    else:
        print("用法: python extractor.py [extract|import|parse]")
