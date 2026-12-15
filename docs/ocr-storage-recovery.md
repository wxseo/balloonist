# Balloonist SQLite 故障恢复与验证

适用基线为 5194278。生产操作由服务器管理员逐阶段执行，先反馈每阶段输出，再决定是否继续。保持 OCR 停服和入口维护状态，其他容器不动。核对任何输出时隐藏个人数据和密钥。

## 已确认的原因

生产统计显示 11,726 条修改的前后 JSON 合计 8,551.99 MiB。工作台在编辑暂停 600 ms 后 PUT 整份状态，保存中有新编辑会排队重试，退出页面也有保存路径。不能从记录数反推每次鼠标移动发出了多少请求。页面撤销和重做使用浏览器内存栈，后端 GET annotation-revisions 另行返回快照。没有发现独立的服务端回退 API。清空旧快照会失去这部分历史，jobs 内的最终状态保留。

启动内存来自 jobs 全表 fetchall、JSON 解码和常驻对象。旧 load_job 同样调用 load_jobs。Linux 记录过宿主机 OOM，具体每次退出无法仅凭现存日志归因。以下实验使用清空历史后的同一份合成库，独立复现了全量加载导致的 OOM。

## 实验与复现

在独立 checkout 中运行，使用空白 data 目录、已安装项目依赖的 Python 和测试环境，不载入生产 .env。seed 1 需要约 10 GiB 以上空闲空间。measure 会更新合成库的计数缓存。切勿使用业务库运行基准。

```bash
python -m scripts.bench_job_store prototype
python -m scripts.bench_job_store seed /tmp/demo.db
python scripts/compact_jobs.py /tmp/demo.db
python scripts/compact_jobs.py /tmp/demo.db --write
python -m scripts.bench_job_store measure /tmp/demo.db
python -m scripts.bench_job_store seed /tmp/scale.db 3
python -m scripts.bench_job_store measure /tmp/scale.db
python -m pytest -q tests saas_private/tests
```

完整启动复测时，将 demo.db.compact 分别复制为两个隔离目录的 data/jobs.sqlite3，分别运行基线和新版。容器使用 --network none --memory 1g --memory-swap 1g。退出后通过 docker inspect 查看 State.OOMKilled 和 State.ExitCode。用 scale.db 重测新版。探针如下。

```python
import time, resource
start = time.monotonic()
from app import main
from fastapi.testclient import TestClient
assert TestClient(main.app).get("/api/health").status_code == 200
print(time.monotonic()-start, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
for _ in range(3):
    start = time.monotonic()
    print(main.list_recent_jobs(main.CurrentUser(user_id="1")).total, time.monotonic()-start)
```

实测数据为本地单次样本。数据按生产计数和字段大小构造，使用随机尺寸和坐标，结果结构及用户分布不等同于生产。第二轮合成库有 453 个用户、935 个任务、11,726 个版本，最大结果 14.30 MiB。三倍规模测试使用 2,805 个任务，不重复生成历史。Docker Hub 超时，使用已有 Ubuntu 24.04 镜像挂载 Linux ARM64 CPython 3.11 和依赖运行应用。没有构建正式镜像。

| 测量 | 基线 | 新版 |
|---|---:|---:|
| Linux 1 GiB，935 任务 | 137，OOMKilled=true | 1.457 s，206.5 MiB 峰值 RSS |
| Linux 1 GiB，2,805 任务 | 未跑 | 1.533 s，206.4 MiB |
| Mac 健康检查，935 任务 | 13.895 s | 0.664 s |
| Mac 峰值 / 健康检查时 RSS | 1263 / 902 MiB | 139 / 139 MiB |
| Mac 用户列表 3 条，首次 / 第三次 | 5.52 / 0.18 ms | 17.73 / 0.36 ms |
| 首轮合成库 Mac 查单条 | 18.385 s | 4.05 ms |
| Mac 独立历史写入均值，12 次 | 7.02 ms | 6.32 ms |
| 读取全部留存历史 | 60.7 ms，12 条 | 52.0 ms，10 条 |

首次访问旧任务按需补齐计数，后续列表仅读取摘要。查询计划分别命中任务主键、idx_jobs_user_updated 和 idx_annotation_revisions_job。新任务完成或失败即从本地活动字典移出。已验证本地模式，未在线验证 Celery、PostgreSQL、真实登录、外部模型或长期运行的 OCR 峰值。PostgreSQL 独立审计表未迁移或裁剪。

十次模拟修改的原始双快照 7,637,500 字节，单快照 3,818,750 字节，zlib 1 级 1,223,431 字节，6 级 1,030,951 字节。压缩分别用时约 21 和 94 ms。替换单个列表元素的逆向差量只需 1,870 字节，但原型不覆盖插入、删除和重排，依赖连续回放。选择一级压缩以独立读取前后版本，保持返回格式，兼容旧 TEXT。每任务上限 10 条限制记录数，大小仍随任务和标注复杂度增长。按此次样本，935 个任务各留 10 条约需 1.07 GiB 的历史载荷。真实压缩率需上线后复核。

Linux 与 Mac 两次迁移均从 9,343,774,720 字节得到 360,681,472 字节，耗时 23.06 和 18.50 秒，Mac 峰值约 131 MiB。表结构、触发器、视图、索引、序列、逐表带类型与长度的 SHA-256、完整性、外键和空历史检查均通过。校验包括文件路径字段，不证明磁盘上的原文件都还存在。单元测试另覆盖附加表、触发器、切换回滚、空间不足、残留日志、写入中断、并发淘汰、过期写入、重复提交与重放。

基线 611 通过，修复后 618 通过。两者同一条营销页面标题断言失败，见 saas_private/tests/test_marketing_pages.py。verify 隔离 Stub 实测工作台 200、任务完成、列表和 Excel 200、删除 200。full+vertical-v3 共三次请求，尺寸 865×552、552×865、552×865，56.600 框宽 11.4 高 84.15。非法 provider 返回 400，请求数未增加。

## 第一步，仅预检

通过 SSH 或服务器文件管理器将 ocr-rescue-5194278.tar.gz 上传到 /root，不放入网站公开目录。用 root 执行。

```bash
cd /root &&
echo 'edb87d7aad5613a7def2d9ba9df11a1b938d85c9d11426a1f3a2b9a5422a485e  ocr-rescue-5194278.tar.gz' | sha256sum -c - &&
test ! -e ocr-rescue-5194278 &&
tar xzf ocr-rescue-5194278.tar.gz &&
bash ocr-rescue-5194278/scripts/check_ocr_storage.sh
```

已解压时仅重跑最后一条。预检以只读模式扫描全库，低峰期执行。遇到 DIFF、容器未停、路径不匹配、未知部署方式、SQLite 日志、WAL、文件被占用、完整性错误、空间不足或计数异常即暂停。不要手删日志。确认 Compose 项目、服务、配置文件和镜像对应，所有 API、worker 和定时写入均停止。旧源码差异须先对照适配。

## 第二步，生成新库

仅在第一步确认后执行。维持停写直到切换完成。脚本要求 Python 3.6+，生产旧版 SQLite 如不支持现有 schema 则停下。默认禁止覆盖输出和 partial。

```bash
cd /www/wwwroot/bubble.biqs.cn &&
python3 /root/ocr-rescue-5194278/scripts/compact_jobs.py data/jobs.sqlite3 --write &&
ls -lh data/jobs.sqlite3* && df -h data
```

必须看到 VERIFIED 并核对用户、任务、反馈、排除历史数量。原库继续占用 8.7 GiB，保留期间磁盘空闲会减少。未获许可不可移除原库。新库权限为 0600，核对容器运行用户及宿主文件属主。确认预检以来没有写入。若服务有多个 Compose 文件、额外 worker 或自定义启动参数，按真实配置调整后续步骤。

## 第三步，切换和验证

仅适用于原项目使用单一 docker-compose.yml 且项目名与当前目录解析结果一致。保持公网入口维护，先核实可用内存和原容器配置。覆盖文件复用本机原镜像，仅挂载四个补丁文件，临时禁止自动重启和启动清理，避免匿名任务或过期文件被删除。配置预检失败不要切换。仅当原镜像保留标签尚未被占用时执行。

```bash
(
set -eu
cd /www/wwwroot/bubble.biqs.cn
override=/root/ocr-rescue-5194278/compose.storage.yml
test "$(docker inspect drawing-ocr --format '{{.State.Running}}')" = false
test "$(docker compose ps -aq drawing-ocr)" = "$(docker inspect drawing-ocr --format '{{.Id}}')"
docker compose -f docker-compose.yml -f "$override" config --quiet
if docker image inspect drawing-ocr:pre-storage-5194278 >/dev/null 2>&1; then exit 1; fi
docker tag "$(docker inspect drawing-ocr --format '{{.Image}}')" drawing-ocr:pre-storage-5194278
test -s data/jobs.sqlite3.compact
test ! -e data/jobs.sqlite3.original
for ext in -wal -shm -journal; do test ! -e "data/jobs.sqlite3$ext"; done
ln data/jobs.sqlite3 data/jobs.sqlite3.original
mv -T data/jobs.sqlite3.compact data/jobs.sqlite3
docker compose -f docker-compose.yml -f "$override" up -d --no-deps --no-build --pull never drawing-ocr
)
```

```bash
docker inspect drawing-ocr --format '{{.State.Status}} {{.State.OOMKilled}} {{.RestartCount}}'
docker exec drawing-ocr curl -fsS http://127.0.0.1:8000/api/health
docker stats --no-stream drawing-ocr
free -h
df -h /www/wwwroot/bubble.biqs.cn/data
```

先验证健康状态及资源占用，再用受控账号核对历史列表、图纸、最终标注和 Excel。开放写入前确认回滚边界。开放后复查标注保存、刷新、权限、任务完成和版本上限。跟踪内核 OOM、磁盘和容器内存。临时覆盖只用于救援，后续应把补丁合入正常镜像构建并复核清理策略、自动重启和容量，不能直接用旧镜像读新压缩快照。

## 回滚

仅在未开放业务写入、确认无新数据且已停下所有写入进程时执行。保留失败的新库和原库。若已经产生新数据，先停写并核对增量，禁止直接换回旧库。若切换中断且 original 与当前库仍是同一 inode，说明还没有换库，勿重复执行。

```bash
(
set -eu
cd /www/wwwroot/bubble.biqs.cn
docker stop drawing-ocr
test -s data/jobs.sqlite3.original
test ! data/jobs.sqlite3 -ef data/jobs.sqlite3.original
test ! -e data/jobs.sqlite3.failed
for ext in -wal -shm -journal; do test ! -e "data/jobs.sqlite3$ext"; done
ln data/jobs.sqlite3 data/jobs.sqlite3.failed
mv -T data/jobs.sqlite3.original data/jobs.sqlite3
)
```

优先保留新版程序读取原库，避免旧版再次全量加载。需要完全撤回代码时，保持服务停止，使用原 Compose 配置和保留镜像恢复容器定义，确认内存风险得到控制后再启动。生产切换、登录和回滚未实际执行。
