"""
数据导入脚本 - 将 JSON 法规数据导入知识库数据库
运行方式: python import_data.py
"""
import os
import sys
import json
import sqlite3

# 确保能找到 app.py
sys.path.insert(0, os.path.dirname(__file__))

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'knowledge.db')
JSON_DIR = os.path.join(os.path.dirname(__file__), 'data', 'json')


def get_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.enable_load_extension(True)
    try:
        db.load_extension("fts5")
    except sqlite3.OperationalError:
        pass
    db.enable_load_extension(False)
    return db


def init_db():
    """初始化数据库表结构"""
    db = sqlite3.connect(DB_PATH)
    db.executescript('''
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            doc_number TEXT DEFAULT '',
            issuer TEXT DEFAULT '',
            publish_date TEXT DEFAULT '',
            category TEXT DEFAULT '',
            file_path TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS clauses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id INTEGER NOT NULL,
            clause_title TEXT DEFAULT '',
            clause_number TEXT DEFAULT '',
            content TEXT NOT NULL,
            interpretation TEXT DEFAULT '',
            sort_order INTEGER DEFAULT 0,
            FOREIGN KEY (doc_id) REFERENCES documents(id)
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS clauses_fts USING fts5(
            content, clause_title, interpretation,
            content='clauses',
            content_rowid='id',
            tokenize='unicode61 remove_diacritics 2'
        );

        CREATE TRIGGER IF NOT EXISTS clauses_ai AFTER INSERT ON clauses BEGIN
            INSERT INTO clauses_fts(rowid, content, clause_title, interpretation)
            VALUES (new.id, new.content, new.clause_title, new.interpretation);
        END;

        CREATE TRIGGER IF NOT EXISTS clauses_ad AFTER DELETE ON clauses BEGIN
            INSERT INTO clauses_fts(clauses_fts, rowid, content, clause_title, interpretation)
            VALUES ('delete', old.id, old.content, old.clause_title, old.interpretation);
        END;

        CREATE TRIGGER IF NOT EXISTS clauses_au AFTER UPDATE ON clauses BEGIN
            INSERT INTO clauses_fts(clauses_fts, rowid, content, clause_title, interpretation)
            VALUES ('delete', old.id, old.content, old.clause_title, old.interpretation);
            INSERT INTO clauses_fts(rowid, content, clause_title, interpretation)
            VALUES (new.id, new.content, new.clause_title, new.interpretation);
        END;
    ''')
    db.commit()
    db.close()
    print("数据库表结构初始化完成")


def import_json_file(filepath):
    """导入单个 JSON 文件"""
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if isinstance(data, dict):
        data = [data]

    db = get_db()
    count = 0
    for doc in data:
        title = (doc.get('title') or '').strip()
        doc_number = (doc.get('doc_number') or '').strip()
        if not title:
            continue

        # 去重检查
        existing = db.execute(
            'SELECT id FROM documents WHERE title = ? AND doc_number = ?',
            (title, doc_number)
        ).fetchone()
        if existing:
            print(f"  [跳过] 已存在: {title}")
            continue

        cursor = db.execute(
            '''INSERT INTO documents (title, doc_number, issuer, publish_date, category)
               VALUES (?, ?, ?, ?, ?)''',
            (title, doc_number,
             (doc.get('issuer') or '').strip(),
             (doc.get('publish_date') or '').strip(),
             (doc.get('category') or '').strip())
        )
        doc_id = cursor.lastrowid

        clauses = doc.get('clauses', [])
        for i, clause in enumerate(clauses):
            db.execute(
                '''INSERT INTO clauses (doc_id, clause_title, clause_number, content, interpretation, sort_order)
                   VALUES (?, ?, ?, ?, ?, ?)''',
                (doc_id,
                 (clause.get('title') or '').strip(),
                 (clause.get('number') or '').strip(),
                 (clause.get('content') or '').strip(),
                 (clause.get('interpretation') or '').strip(),
                 i)
            )

        print(f"  [导入] {title} -> ID:{doc_id} ({len(clauses)} 条条款)")
        count += 1

    db.commit()
    db.close()
    return count


def rebuild_fts():
    """重建全文索引"""
    db = sqlite3.connect(DB_PATH)
    try:
        db.execute("INSERT INTO clauses_fts(clauses_fts) VALUES('rebuild')")
        db.commit()
        print("全文索引重建完成")
    except Exception as e:
        print(f"重建全文索引失败: {e}")
    db.close()


def show_stats():
    """显示数据统计"""
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    doc_count = db.execute('SELECT COUNT(*) FROM documents').fetchone()[0]
    clause_count = db.execute('SELECT COUNT(*) FROM clauses').fetchone()[0]

    print(f"\n{'='*50}")
    print(f"知识库统计")
    print(f"{'='*50}")
    print(f"文档总数: {doc_count}")
    print(f"条款总数: {clause_count}")

    rows = db.execute(
        'SELECT category, COUNT(*) as cnt FROM documents WHERE category != "" GROUP BY category'
    ).fetchall()
    if rows:
        print(f"\n按分类:")
        for r in rows:
            print(f"  {r['category']}: {r['cnt']} 篇")

    db.close()


def main():
    print("=" * 50)
    print("内控管理知识库 - 数据导入工具")
    print("=" * 50)

    # 1. 初始化数据库
    print("\n[1/3] 初始化数据库...")
    init_db()

    # 2. 导入 JSON 数据
    print("\n[2/3] 导入法规数据...")
    if not os.path.exists(JSON_DIR):
        print(f"  JSON 目录不存在: {JSON_DIR}")
        return

    json_files = sorted([f for f in os.listdir(JSON_DIR) if f.endswith('.json')])
    if not json_files:
        print("  未找到 JSON 文件")
        return

    total_docs = 0
    for fname in json_files:
        fpath = os.path.join(JSON_DIR, fname)
        print(f"\n  文件: {fname}")
        count = import_json_file(fpath)
        total_docs += count

    print(f"\n  共导入 {total_docs} 篇文档")

    # 3. 重建索引
    print("\n[3/3] 重建全文索引...")
    rebuild_fts()

    # 4. 显示统计
    show_stats()
    print("\n导入完成！运行 `python app.py` 启动知识库。")


if __name__ == '__main__':
    main()
