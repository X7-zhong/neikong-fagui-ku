"""
内控法规文件下载器
尝试从公开来源下载相关法规 PDF 文件
"""
import os
import requests
import json
import re
from urllib.parse import urlparse

PDF_DIR = os.path.join(os.path.dirname(__file__), 'pdfs')
os.makedirs(PDF_DIR, exist_ok=True)

# 法规文件清单
DOCUMENTS = [
    # === 企业内部控制基本规范 ===
    {
        "title": "企业内部控制基本规范",
        "doc_number": "财会[2008]7号",
        "issuer": "财政部、证监会、审计署、银监会、保监会",
        "publish_date": "2008-05-22",
        "category": "内部控制基本规范",
        "urls": [
            "https://www.gov.cn/gongbao/content/2008/content_1152050.htm",
        ]
    },
    # === 18项应用指引 ===
    {
        "title": "企业内部控制应用指引第1号——组织架构",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第2号——发展战略",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第3号——人力资源",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第4号——社会责任",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第5号——企业文化",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第6号——资金活动",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第7号——采购业务",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第8号——资产管理",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第9号——销售业务",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第10号——研究与开发",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第11号——工程项目",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第12号——担保业务",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第13号——业务外包",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第14号——财务报告",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第15号——全面预算",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第16号——合同管理",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第17号——内部信息传递",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    {
        "title": "企业内部控制应用指引第18号——信息系统",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制应用指引",
        "urls": []
    },
    # === 评价和审计指引 ===
    {
        "title": "企业内部控制评价指引",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制评价与审计",
        "urls": []
    },
    {
        "title": "企业内部控制审计指引",
        "doc_number": "财会[2010]11号",
        "issuer": "财政部",
        "publish_date": "2010-04-15",
        "category": "内部控制评价与审计",
        "urls": []
    },
    # === 法律 ===
    {
        "title": "中华人民共和国公司法",
        "doc_number": "主席令第15号",
        "issuer": "全国人大常委会",
        "publish_date": "2023-12-29",
        "category": "法律法规",
        "urls": []
    },
    {
        "title": "中华人民共和国证券法",
        "doc_number": "主席令第14号",
        "issuer": "全国人大常委会",
        "publish_date": "2019-12-28",
        "category": "法律法规",
        "urls": []
    },
    {
        "title": "中华人民共和国会计法",
        "doc_number": "主席令第28号",
        "issuer": "全国人大常委会",
        "publish_date": "2024-06-28",
        "category": "法律法规",
        "urls": []
    },
    {
        "title": "中华人民共和国预算法",
        "doc_number": "主席令第12号",
        "issuer": "全国人大常委会",
        "publish_date": "2014-08-31",
        "category": "法律法规",
        "urls": []
    },
    {
        "title": "中华人民共和国税收征收管理法",
        "doc_number": "主席令第23号",
        "issuer": "全国人大常委会",
        "publish_date": "2015-04-24",
        "category": "法律法规",
        "urls": []
    },
    # === 国资委、财政部、证监会文件 ===
    {
        "title": "关于加快构建中央企业内部控制体系有关事项的通知",
        "doc_number": "国资发评价[2012]68号",
        "issuer": "国资委",
        "publish_date": "2012-05-07",
        "category": "国企内控",
        "urls": []
    },
    {
        "title": "关于提高上市公司年报信息披露质量的通知",
        "doc_number": null,
        "issuer": "证监会",
        "publish_date": "2024-01-01",
        "category": "信息披露",
        "urls": []
    },
    {
        "title": "关于上市公司内控信息披露的相关规定",
        "doc_number": null,
        "issuer": "证监会",
        "publish_date": "2023-01-01",
        "category": "信息披露",
        "urls": []
    },
    {
        "title": "财政部关于全面推进行政事业单位内部控制建设的指导意见",
        "doc_number": "财会[2015]24号",
        "issuer": "财政部",
        "publish_date": "2015-12-21",
        "category": "行政事业单位内控",
        "urls": []
    },
    {
        "title": "行政事业单位内部控制规范（试行）",
        "doc_number": "财会[2012]21号",
        "issuer": "财政部",
        "publish_date": "2012-11-29",
        "category": "行政事业单位内控",
        "urls": []
    },
    {
        "title": "上市公司治理准则",
        "doc_number": "证监会公告[2018]29号",
        "issuer": "证监会",
        "publish_date": "2018-09-30",
        "category": "公司治理",
        "urls": []
    },
    {
        "title": "关于进一步提升上市公司财务报告内部控制有效性的通知",
        "doc_number": "财会[2022]8号",
        "issuer": "财政部",
        "publish_date": "2022-03-02",
        "category": "国企内控",
        "urls": []
    },
]

def download_pdf(url, save_path):
    """下载 PDF 文件"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                      '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    try:
        # 首先尝试直接下载
        resp = requests.get(url, headers=headers, timeout=30, allow_redirects=True)
        content_type = resp.headers.get('Content-Type', '').lower()

        if 'html' in content_type:
            print(f"  [跳过] {url} 返回 HTML，可能需要手动保存为 PDF")
            return False

        if 'pdf' in content_type or url.lower().endswith('.pdf'):
            with open(save_path, 'wb') as f:
                f.write(resp.content)
            print(f"  [成功] 已下载: {save_path}")
            return True
        else:
            print(f"  [未知] Content-Type: {content_type}")
            return False
    except Exception as e:
        print(f"  [失败] 下载出错: {e}")
        return False

def search_and_download():
    """搜索并下载法规文件"""
    import urllib.parse

    print("=" * 60)
    print("内控法规文件下载器")
    print("=" * 60)
    print(f"共 {len(DOCUMENTS)} 个文件待处理\n")

    success_count = 0
    for doc in DOCUMENTS:
        # 生成安全的文件名
        safe_title = re.sub(r'[\\/:*?"<>|]', '_', doc['title'])
        pdf_path = os.path.join(PDF_DIR, f"{safe_title}.pdf")

        if os.path.exists(pdf_path):
            file_size = os.path.getsize(pdf_path)
            if file_size > 1000:
                print(f"[已存在] {doc['title']} ({file_size/1024:.1f} KB)")
                success_count += 1
                continue

        print(f"\n[处理] {doc['title']}")
        print(f"       文号: {doc['doc_number'] or '无'}")
        print(f"       发布机构: {doc['issuer']}")

        downloaded = False
        for url in doc.get('urls', []):
            if url:
                print(f"  尝试下载: {url}")
                if download_pdf(url, pdf_path):
                    downloaded = True
                    success_count += 1
                    break

        if not downloaded:
            # 尝试搜索 PDF 链接
            search_query = f"{doc['title']} PDF"
            encoded = urllib.parse.quote(search_query)
            search_url = f"https://www.google.com/search?q={encoded}"

            print(f"  未找到直接下载链接。请手动下载PDF后放入: {PDF_DIR}")
            print(f"  建议搜索: {search_query}")

    print(f"\n{'=' * 60}")
    print(f"下载完成: {success_count}/{len(DOCUMENTS)}")

def list_pdfs():
    """列出已下载的 PDF 文件"""
    print("\n已下载的 PDF 文件:")
    for f in sorted(os.listdir(PDF_DIR)):
        if f.endswith('.pdf'):
            size = os.path.getsize(os.path.join(PDF_DIR, f))
            print(f"  {f} ({size/1024:.1f} KB)")

if __name__ == '__main__':
    import sys
    if '--list' in sys.argv:
        list_pdfs()
    else:
        search_and_download()
