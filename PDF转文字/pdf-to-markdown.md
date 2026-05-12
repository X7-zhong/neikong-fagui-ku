---
inclusion: manual
---

# PDF 批量转 Markdown（MineRU API）

通过 MineRU Precision Extract API 将 PDF 批量转为 Markdown。支持大文件自动拆分（>200页）、页数缓存、断点续传、并发处理。

## 项目文件

- 配置: `#[[file:公告转换/config.py]]`
- 转换脚本: `#[[file:公告转换/batch_convert.py]]`
- Wiki构建: `#[[file:公告转换/build_wiki.py]]`
- 页数缓存: `公告转换/page_cache.json`（自动生成）

## 快速使用

1. 修改 `config.py` 中的 `MINERU_TOKEN`、`INPUT_DIR`、`OUTPUT_DIR`
2. 运行 `python batch_convert.py`
3. 可选：运行 `python build_wiki.py` 生成 Obsidian 知识库

## 配置项说明

| 配置 | 说明 | 默认值 |
|------|------|--------|
| MINERU_TOKEN | MineRU API Token（mineru.net 获取） | 必填 |
| INPUT_DIR | PDF 文件夹路径（只扫根目录，不递归子目录） | 必填 |
| OUTPUT_DIR | 输出 Markdown 文件夹 | 必填 |
| DONE_DIR | 已转换文件夹（用于增量跳过） | 可选 |
| SKIP_KEYWORDS | 跳过含关键词的文件名 | ["摘要"] |
| MODEL_VERSION | vlm（推荐）/ pipeline | vlm |
| MAX_PAGES_PER_FILE | 超过此页数自动拆分 | 200 |
| BATCH_SIZE | 小文件每批上传数 | 30 |
| BIG_FILE_CONCURRENCY | 大文件每批并发数 | 10 |
| BATCH_WAIT | 批次间等待秒数（避免限速） | 65 |
| POLL_INTERVAL / POLL_INTERVAL_HEAVY | 轮询间隔（正常/重负载） | 10 / 30 |

## 工作流程

### 阶段1：小文件批量处理（≤200页）
每 BATCH_SIZE 个文件打包为一个 batch 上传，轮询完成后逐个下载 zip 中的 full.md。

### 阶段2：大文件并发处理（>200页）
每 BIG_FILE_CONCURRENCY 个大文件一组：拆分为 ≤200 页的分段 → 所有分段合并为一个 batch 上传 → 轮询 → 按原文件名分组下载合并。

### 断点续传
脚本启动时自动扫描 OUTPUT_DIR 和 DONE_DIR 中已有的 .md 文件，跳过已完成的。页数缓存（page_cache.json）避免重复读取 PDF 页数。

## MineRU API 要点

| 接口 | 用途 |
|------|------|
| POST `/api/v4/file-urls/batch` | 申请上传URL（≤200文件/批） |
| PUT `file_urls[i]` | 上传文件到OSS |
| GET `/api/v4/extract-results/batch/{batch_id}` | 轮询结果 |

- 认证: `Authorization: Bearer {token}`
- 限速: 50 文件/分钟，触发返回 HTTP 429
- 结果 zip 中提取 `full.md` 即为 Markdown
- 状态: waiting-file → pending → running → done/failed

## 常见问题

| 问题 | 原因 | 解决 |
|------|------|------|
| pages exceeds limit (200) | 文件超200页 | 脚本自动拆分 |
| HTTP 429 | 限速 | 脚本自动重试+退避 |
| Ignoring wrong pointing object | PDF内部结构瑕疵 | 已抑制，不影响功能 |
| 页数统计慢 | 首次需读取所有PDF | page_cache.json 缓存后秒级 |
| FileNotFoundError | 文件被移动 | 确保运行期间不移动PDF |
