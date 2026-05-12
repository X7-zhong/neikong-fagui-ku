"""
内控法规文件下载器
从政府公开来源下载/搜索相关法规 PDF 文件
"""
import os
import re
import sys
import requests
from urllib.parse import quote

PDF_DIR = os.path.join(os.path.dirname(__file__), 'pdfs')
os.makedirs(PDF_DIR, exist_ok=True)

# 政府公开来源 URL 映射
# 注：部分政府网站可能更新URL结构，如遇404请手动搜索
GOV_URLS = {
    "企业内部控制基本规范": [
        "https://www.gov.cn/gongbao/content/2008/content_1152050.htm",
    ],
    # 财会[2010]11号 全套指引在财政部官网
    "企业内部控制配套指引": [
        "https://www.mof.gov.cn/gongzhongcanyu/yijianzhengji/201004/t20100426_290108.htm",
        "http://kjs.mof.gov.cn/zuixinfabu/201004/t20100426_290108.htm",
    ],
    # 公司法
    "中华人民共和国公司法": [
        "https://www.gov.cn/yaowen/liebiao/202312/content_6923395.htm",
    ],
    # 证券法
    "中华人民共和国证券法": [
        "https://www.gov.cn/xinwen/2019-12/29/content_5464866.htm",
    ],
    # 会计法
    "中华人民共和国会计法": [
        "https://www.gov.cn/yaowen/liebiao/202406/content_6960290.htm",
    ],
    # 预算法
    "中华人民共和国预算法": [
        "https://www.gov.cn/guoqing/2021-10/29/content_5647624.htm",
    ],
    # 国资委文件
    "关于加快构建中央企业内部控制体系有关事项的通知": [
        "http://www.sasac.gov.cn/n2588035/n2588320/n2588335/c4262793/content.html",
    ],
    # 上市公司治理准则
    "上市公司治理准则": [
        "http://www.csrc.gov.cn/csrc/c100028/c1000468/content.shtml",
    ],
    # 行政事业单位内控
    "行政事业单位内部控制规范（试行）": [
        "https://www.mof.gov.cn/gongzhongcanyu/yijianzhengji/201212/t20121203_707733.htm",
    ],
    # 财会[2015]24号
    "关于全面推进行政事业单位内部控制建设的指导意见": [
        "http://kjs.mof.gov.cn/zhengcefabu/201512/t20151229_1629590.htm",
    ],
    # 财会[2022]8号
    "关于进一步提升上市公司财务报告内部控制有效性的通知": [
        "http://kjs.mof.gov.cn/zhengcefabu/202203/t20220318_3795918.htm",
    ],
}

# PDF 直接下载链接（已知的PDF直链）
PDF_DIRECT_URLS = {
}


def download_pdf(url, save_path):
    """下载 PDF 或 HTML 内容，HTML 页面尝试提取文本"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                      '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    try:
        resp = requests.get(url, headers=headers, timeout=30, allow_redirects=True)
        content_type = resp.headers.get('Content-Type', '').lower()
        ct = resp.headers.get('Content-Type', '')

        if 'pdf' in ct or url.lower().endswith('.pdf'):
            with open(save_path, 'wb') as f:
                f.write(resp.content)
            print(f"  [PDF] 已下载: {save_path} ({len(resp.content)/1024:.0f} KB)")
            return True
        elif 'html' in ct:
            # 保存 HTML 文件，后续可用 html2text 转换
            html_path = save_path.replace('.pdf', '.html')
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(resp.text)
            print(f"  [HTML] 已保存: {html_path} ({len(resp.text)/1024:.0f} KB)")
            print(f"         请用浏览器打开后另存为PDF: {url}")
            return True
        else:
            with open(save_path, 'wb') as f:
                f.write(resp.content)
            print(f"  [未知类型:{ct}] 已保存: {save_path}")
            return True
    except Exception as e:
        print(f"  [失败] 下载出错: {e}")
        return False


def search_and_download():
    """搜索并下载法规文件"""
    print("=" * 60)
    print("  内控法规文件下载器")
    print("=" * 60)
    print(f"共 {len(DOCUMENTS)} 个文件待处理\n")

    success_count = 0
    for doc in DOCUMENTS:
        safe_title = re.sub(r'[\\/:*?"<>|]', '_', doc['title'])
        pdf_path = os.path.join(PDF_DIR, f"{safe_title}.pdf")

        if os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 1000:
            sz = os.path.getsize(pdf_path) / 1024
            print(f"[已存在] {doc['title']} ({sz:.0f} KB)")
            success_count += 1
            continue

        print(f"\n[处理] {doc['title']}")
        print(f"       文号: {doc['doc_number'] or '无'}")
        print(f"       发布机构: {doc['issuer']}")

        downloaded = False
        for url in doc.get('urls', []):
            if url:
                print(f"  尝试: {url}")
                if download_pdf(url, pdf_path):
                    downloaded = True
                    success_count += 1
                    break

        if not downloaded:
            search_query = f"{doc['title']} {doc.get('doc_number', '') or ''} PDF"
            encoded = quote(search_query)
            print(f"  [提示] 未自动下载到PDF。请尝试：")
            print(f"         1. 浏览器搜索: {search_query}")
            print(f"         2. 访问政府网站下载")
            print(f"         3. 将PDF放入: {PDF_DIR}")
            print(f"         搜索链接: https://www.google.com/search?q={encoded}")

    print(f"\n{'=' * 60}")
    print(f"结果: {success_count}/{len(DOCUMENTS)}")


def list_pdfs():
    """列出已下载的 PDF 文件"""
    files = [f for f in sorted(os.listdir(PDF_DIR)) if f.endswith('.pdf')]
    if not files:
        print("\n(pdfs/ 目录为空，暂无PDF文件)")
        return
    print(f"\n已下载的 PDF 文件 ({len(files)}):")
    for f in files:
        sz = os.path.getsize(os.path.join(PDF_DIR, f)) / 1024
        print(f"  {f} ({sz:.0f} KB)")


def generate_urls(doc):
    """根据文档信息自动生成可能的政府网站 URL"""
    title = doc['title']
    results = []

    # 从 GOV_URLS 获取已知链接
    for key, urls in GOV_URLS.items():
        if key in title or title in key:
            results.extend(urls)
            break

    # 按发布机构生成搜索链接
    issuer_urls = {
        "财政部": "https://www.mof.gov.cn",
        "证监会": "http://www.csrc.gov.cn",
        "国资委": "http://www.sasac.gov.cn",
        "全国人大常委会": "https://www.npc.gov.cn",
    }
    for issuer, base in issuer_urls.items():
        if issuer in doc.get('issuer', ''):
            results.append(f"{base}")

    return results


# 构建完整的文档清单（自动填充 URL）
DOCUMENTS_BUILDER = [
    {"title": "企业内部控制基本规范", "doc_number": "财会[2008]7号",
     "issuer": "财政部、证监会、审计署、银监会、保监会",
     "publish_date": "2008-05-22", "category": "内部控制基本规范"},
    {"title": "企业内部控制应用指引第1号——组织架构", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第2号——发展战略", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第3号——人力资源", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第4号——社会责任", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第5号——企业文化", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第6号——资金活动", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第7号——采购业务", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第8号——资产管理", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第9号——销售业务", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第10号——研究与开发", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第11号——工程项目", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第12号——担保业务", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第13号——业务外包", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第14号——财务报告", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第15号——全面预算", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第16号——合同管理", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第17号——内部信息传递", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制应用指引第18号——信息系统", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制应用指引"},
    {"title": "企业内部控制评价指引", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制评价与审计"},
    {"title": "企业内部控制审计指引", "doc_number": "财会[2010]11号",
     "issuer": "财政部", "publish_date": "2010-04-15", "category": "内部控制评价与审计"},
    {"title": "中华人民共和国公司法", "doc_number": "主席令第15号",
     "issuer": "全国人大常委会", "publish_date": "2023-12-29", "category": "法律法规"},
    {"title": "中华人民共和国证券法", "doc_number": "主席令第14号",
     "issuer": "全国人大常委会", "publish_date": "2019-12-28", "category": "法律法规"},
    {"title": "中华人民共和国会计法", "doc_number": "主席令第28号",
     "issuer": "全国人大常委会", "publish_date": "2024-06-28", "category": "法律法规"},
    {"title": "中华人民共和国预算法", "doc_number": "主席令第12号",
     "issuer": "全国人大常委会", "publish_date": "2014-08-31", "category": "法律法规"},
    {"title": "中华人民共和国税收征收管理法", "doc_number": "主席令第23号",
     "issuer": "全国人大常委会", "publish_date": "2015-04-24", "category": "法律法规"},
    {"title": "关于加快构建中央企业内部控制体系有关事项的通知",
     "doc_number": "国资发评价[2012]68号", "issuer": "国资委",
     "publish_date": "2012-05-07", "category": "国企内控"},
    {"title": "上市公司治理准则", "doc_number": "证监会公告[2018]29号",
     "issuer": "证监会", "publish_date": "2018-09-30", "category": "公司治理"},
    {"title": "关于进一步提升上市公司财务报告内部控制有效性的通知",
     "doc_number": "财会[2022]8号", "issuer": "财政部",
     "publish_date": "2022-03-02", "category": "国企内控"},
    {"title": "行政事业单位内部控制规范（试行）",
     "doc_number": "财会[2012]21号", "issuer": "财政部",
     "publish_date": "2012-11-29", "category": "行政事业单位内控"},
    {"title": "关于全面推进行政事业单位内部控制建设的指导意见",
     "doc_number": "财会[2015]24号", "issuer": "财政部",
     "publish_date": "2015-12-21", "category": "行政事业单位内控"},
    {"title": "关于强化上市公司及拟上市企业内部控制建设推进内部控制评价和审计的通知",
     "doc_number": "财会[2023]9号", "issuer": "财政部、证监会",
     "publish_date": "2023-04-07", "category": "信息披露"},
    {"title": "关于上市公司内控信息披露的相关规定",
     "doc_number": "", "issuer": "证监会",
     "publish_date": "2023-01-01", "category": "信息披露"},
]


def build_documents():
    """构建完整的文档清单，自动填充 URL"""
    docs = []
    for item in DOCUMENTS_BUILDER:
        item['urls'] = generate_urls(item)
        docs.append(item)
    return docs


DOCUMENTS = build_documents()


if __name__ == '__main__':
    if '--list' in sys.argv:
        list_pdfs()
    else:
        search_and_download()
