"""
内控管理知识库 - Flask 后端应用
提供全文检索、文档浏览等功能
"""
import os
import json
import sqlite3
import hashlib
from datetime import datetime
from flask import Flask, g, request, jsonify, render_template, send_from_directory

# 使用绝对路径，避免 Flask debug 重载器因 Unicode 目录名打开数据库失败
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.config.from_mapping(
    DATABASE=os.path.join(_BASE_DIR, 'data', 'knowledge.db'),
    PDF_FOLDER=os.path.join(_BASE_DIR, 'pdfs'),
    DATA_FOLDER=os.path.join(_BASE_DIR, 'data'),
)

# ---------- 数据库操作 ----------

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
        g.db.enable_load_extension(True)
        try:
            g.db.load_extension("fts5")
        except sqlite3.OperationalError:
            pass  # FTS5 可能已内置
        g.db.enable_load_extension(False)
    return g.db

def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    db = sqlite3.connect(app.config['DATABASE'])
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

def rebuild_fts():
    db = sqlite3.connect(app.config['DATABASE'])
    db.executescript('''
        INSERT INTO clauses_fts(clauses_fts) VALUES('rebuild');
    ''')
    db.commit()
    db.close()

# ---------- 检索 API ----------

@app.route('/api/search')
def search():
    """全文检索 API（FTS5 + LIKE 混合检索）"""
    q = request.args.get('q', '').strip()
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    doc_id = request.args.get('doc_id', type=int)

    if not q and not doc_id:
        return jsonify({'results': [], 'total': 0, 'page': page})

    db = get_db()

    if q:
        # 拆分为多个关键词（支持空格/逗号分隔）
        terms = [t.strip() for t in q.replace(',', ' ').split() if t.strip()]

        # 使用 LIKE 模糊匹配（支持中文全文检索）
        like_conditions = []
        like_params = []
        for term in terms:
            like_conditions.append(
                '(c.content LIKE ? OR c.clause_title LIKE ? OR c.interpretation LIKE ?)'
            )
            like_params.extend([f'%{term}%', f'%{term}%', f'%{term}%'])
        like_clause = '(' + ' AND '.join(like_conditions) + ')'

        # FTS5 精确短语匹配（字符级索引）
        fts_conditions = []
        fts_params = []
        for term in terms:
            fts_conditions.append(
                'c.id IN (SELECT rowid FROM clauses_fts WHERE clauses_fts MATCH ?)'
            )
            fts_params.append(term)

        fts_clause = '(' + ' AND '.join(fts_conditions) + ')'

        # 组合条件：FTS5 匹配 OR LIKE 匹配
        all_conditions = [f'({fts_clause} OR {like_clause})']
        all_params = fts_params + like_params

        if doc_id:
            all_conditions.append('c.doc_id = ?')
            all_params.append(doc_id)

        where_clause = ' AND '.join(all_conditions)

        # 排序：FTS5 精确匹配优先
        order_expr = f'''
            CASE WHEN {fts_clause} THEN 0 ELSE 1 END,
            LENGTH(c.content) ASC,
            c.sort_order, c.id
        '''
        order_params = list(fts_params)
    else:
        where_clause = '1=1'
        all_params = [doc_id] if doc_id else []
        order_expr = 'c.sort_order, c.id'
        order_params = []

    # 获取总数
    count_sql = f'SELECT COUNT(*) FROM clauses c WHERE {where_clause}'
    total = db.execute(count_sql, all_params).fetchone()[0]

    # 分页查询
    offset = (page - 1) * per_page
    query_sql = f'''
        SELECT c.id, c.clause_title, c.clause_number, c.content, c.interpretation,
               c.doc_id, d.title as doc_title, d.doc_number, d.issuer, d.publish_date
        FROM clauses c
        JOIN documents d ON c.doc_id = d.id
        WHERE {where_clause}
        ORDER BY {order_expr}
        LIMIT ? OFFSET ?
    '''
    rows = db.execute(query_sql, all_params + order_params + [per_page, offset]).fetchall()

    results = []
    for row in rows:
        content = row['content']
        if q:
            content = highlight_keywords(content, q)
        results.append({
            'id': row['id'],
            'clause_title': row['clause_title'],
            'clause_number': row['clause_number'],
            'content': content,
            'interpretation': row['interpretation'],
            'doc_id': row['doc_id'],
            'doc_title': row['doc_title'],
            'doc_number': row['doc_number'],
            'issuer': row['issuer'],
            'publish_date': row['publish_date'],
        })

    return jsonify({
        'results': results,
        'total': total,
        'page': page,
        'per_page': per_page,
        'pages': (total + per_page - 1) // per_page,
    })

@app.route('/api/documents')
def list_documents():
    """获取文档列表"""
    db = get_db()
    category = request.args.get('category')
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 50))

    conditions = []
    params = []
    if category:
        conditions.append('category = ?')
        params.append(category)

    where = 'WHERE ' + ' AND '.join(conditions) if conditions else ''

    total = db.execute(f'SELECT COUNT(*) FROM documents {where}', params).fetchone()[0]
    offset = (page - 1) * per_page
    rows = db.execute(
        f'SELECT * FROM documents {where} ORDER BY publish_date DESC, id LIMIT ? OFFSET ?',
        params + [per_page, offset]
    ).fetchall()

    return jsonify({
        'documents': [dict(r) for r in rows],
        'total': total,
        'page': page,
        'pages': (total + per_page - 1) // per_page,
    })

@app.route('/api/documents/<int:doc_id>')
def get_document(doc_id):
    """获取文档详情及条款"""
    db = get_db()
    doc = db.execute('SELECT * FROM documents WHERE id = ?', (doc_id,)).fetchone()
    if not doc:
        return jsonify({'error': '文档未找到'}), 404

    clauses = db.execute(
        'SELECT * FROM clauses WHERE doc_id = ? ORDER BY sort_order, id',
        (doc_id,)
    ).fetchall()

    return jsonify({
        'document': dict(doc),
        'clauses': [dict(c) for c in clauses],
        'clause_count': len(clauses),
    })

@app.route('/api/documents/<int:doc_id>/content')
def get_document_content(doc_id):
    """获取文档全文 Markdown"""
    db = get_db()
    doc = db.execute('SELECT * FROM documents WHERE id = ?', (doc_id,)).fetchone()
    if not doc:
        return jsonify({'error': '文档未找到'}), 404

    md_file = doc['file_path']
    if md_file and os.path.exists(md_file):
        with open(md_file, 'r', encoding='utf-8') as f:
            content = f.read()
        return jsonify({'content': content, 'title': doc['title']})
    return jsonify({'content': '', 'title': doc['title']})

@app.route('/api/categories')
def get_categories():
    """获取分类统计"""
    db = get_db()
    rows = db.execute('''
        SELECT category, COUNT(*) as count FROM documents
        WHERE category != '' GROUP BY category ORDER BY count DESC
    ''').fetchall()
    return jsonify({'categories': [dict(r) for r in rows]})

# ---------- 页面路由 ----------

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/document/<int:doc_id>')
def document_page(doc_id):
    return render_template('document.html', doc_id=doc_id)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/api/stats')
def get_stats():
    """获取知识库统计数据（用于情况汇总页）"""
    db = get_db()
    doc_count = db.execute('SELECT COUNT(*) FROM documents').fetchone()[0]
    clause_count = db.execute('SELECT COUNT(*) FROM clauses').fetchone()[0]
    cat_rows = db.execute('''
        SELECT category, COUNT(*) as count FROM documents
        WHERE category != '' GROUP BY category ORDER BY count DESC
    ''').fetchall()
    return jsonify({
        'total_documents': doc_count,
        'total_clauses': clause_count,
        'total_categories': len(cat_rows),
        'categories': [dict(r) for r in cat_rows],
    })

# ---------- 工具函数 ----------

def highlight_keywords(text, keywords):
    """高亮文本中的关键词"""
    import re
    # 分词处理，支持多个关键词
    terms = [k.strip() for k in re.split(r'[，,、\s]+', keywords) if k.strip()]
    for term in terms:
        if not term:
            continue
        # 转义正则特殊字符
        escaped = re.escape(term)
        text = re.sub(
            f'({escaped})',
            r'<strong class="highlight">\1</strong>',
            text,
            flags=re.IGNORECASE
        )
    return text

# ---------- 数据导入函数 ----------

def import_document(title, doc_number='', issuer='', publish_date='',
                     category='', clauses=None, md_content=''):
    """导入文档及条款到数据库"""
    db = sqlite3.connect(app.config['DATABASE'])
    try:
        # 检查是否已存在（通过标题和文号去重）
        existing = db.execute(
            'SELECT id FROM documents WHERE title = ? AND doc_number = ?',
            (title, doc_number)
        ).fetchone()
        if existing:
            doc_id = existing['id']
        else:
            cursor = db.execute(
                '''INSERT INTO documents (title, doc_number, issuer, publish_date, category)
                   VALUES (?, ?, ?, ?, ?)''',
                (title, doc_number, issuer, publish_date, category)
            )
            doc_id = cursor.lastrowid

        if clauses:
            # 清除旧条款
            db.execute('DELETE FROM clauses WHERE doc_id = ?', (doc_id,))
            for i, clause in enumerate(clauses):
                db.execute(
                    '''INSERT INTO clauses (doc_id, clause_title, clause_number, content, interpretation, sort_order)
                       VALUES (?, ?, ?, ?, ?, ?)''',
                    (doc_id, clause.get('title', ''),
                     clause.get('number', ''),
                     clause.get('content', ''),
                     clause.get('interpretation', ''),
                     i)
                )

        # 保存 Markdown 文件路径
        if md_content:
            md_dir = os.path.join(app.config['DATA_FOLDER'], 'markdown')
            os.makedirs(md_dir, exist_ok=True)
            safe_name = f"doc_{doc_id}.md"
            md_path = os.path.join(md_dir, safe_name)
            with open(md_path, 'w', encoding='utf-8') as f:
                f.write(md_content)
            db.execute('UPDATE documents SET file_path = ? WHERE id = ?',
                       (md_path, doc_id))

        db.commit()
        return doc_id
    finally:
        db.close()

def import_from_json(json_path):
    """从 JSON 文件导入数据"""
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if isinstance(data, list):
        for item in data:
            import_document(
                title=item.get('title', ''),
                doc_number=item.get('doc_number', ''),
                issuer=item.get('issuer', ''),
                publish_date=item.get('publish_date', ''),
                category=item.get('category', ''),
                clauses=item.get('clauses', []),
            )
    elif isinstance(data, dict):
        import_document(**data)

def batch_import_from_directory(data_dir):
    """从目录批量导入 JSON 数据"""
    if not os.path.exists(data_dir):
        return
    for fname in os.listdir(data_dir):
        if fname.endswith('.json'):
            import_from_json(os.path.join(data_dir, fname))

# ---------- 应用初始化 ----------

@app.teardown_appcontext
def teardown_db(exc=None):
    close_db()

with app.app_context():
    init_db()

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5000)
